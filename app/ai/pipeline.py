"""
Synchronized inference pipeline with thread-safe queues and mutex.
Ensures frame → segmentation → classification → fusion are correctly sequenced.
"""
import time
import logging
import threading
from queue import Queue, Full, Empty
from enum import Enum
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class PipelineStage(Enum):
    IDLE = "idle"
    FRAME_ACQUISITION = "frame_acquisition"
    PREPROCESSING = "preprocessing"
    SEGMENTATION = "teeth_detection"
    CLASSIFICATION = "classification"
    GRADCAM = "gradcam"
    SENSOR_FUSION = "sensor_fusion"
    COMPLETED = "completed"
    ERROR = "error"


class SyncPipeline:
    def __init__(self, max_queue_size: int = 5):
        self.queue_raw = Queue(maxsize=max_queue_size)
        self.queue_preprocessed = Queue(maxsize=max_queue_size)
        self.queue_segmented = Queue(maxsize=max_queue_size)
        self.queue_classified = Queue(maxsize=max_queue_size)

        self.current_stage = PipelineStage.IDLE
        self.current_scan_id: Optional[str] = None
        self.current_t0: Optional[float] = None

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._stage_callbacks: dict[PipelineStage, list[Callable]] = {
            stage: [] for stage in PipelineStage
        }
        self._progress_callbacks: list[Callable] = []
        self._result_callbacks: list[Callable] = []

    def push_frame(self, frame_bytes: bytes, scan_id: str, t0: float):
        with self._lock:
            if self.current_scan_id != scan_id:
                self._flush_queues()
                self.current_scan_id = scan_id
                self.current_t0 = t0
                self.current_stage = PipelineStage.FRAME_ACQUISITION

        try:
            self.queue_raw.put_nowait({
                "frame": frame_bytes,
                "scan_id": scan_id,
                "t0": t0,
            })
            self._notify_progress(PipelineStage.FRAME_ACQUISITION, 100)
        except Full:
            try:
                self.queue_raw.get_nowait()
                self.queue_raw.put_nowait({
                    "frame": frame_bytes,
                    "scan_id": scan_id,
                    "t0": t0,
                })
            except Empty:
                pass

    def push_preprocessed(self, data: dict):
        try:
            self.queue_preprocessed.put_nowait(data)
        except Full:
            pass

    def push_segmented(self, data: dict):
        try:
            self.queue_segmented.put_nowait(data)
        except Full:
            pass

    def push_classified(self, data: dict):
        try:
            self.queue_classified.put_nowait(data)
        except Full:
            pass

    def get_raw_frame(self, timeout: float = 1.0) -> Optional[dict]:
        try:
            return self.queue_raw.get(timeout=timeout)
        except Empty:
            return None

    def get_preprocessed(self, timeout: float = 1.0) -> Optional[dict]:
        try:
            return self.queue_preprocessed.get(timeout=timeout)
        except Empty:
            return None

    def get_segmented(self, timeout: float = 1.0) -> Optional[dict]:
        try:
            return self.queue_segmented.get(timeout=timeout)
        except Empty:
            return None

    def get_classified(self, timeout: float = 1.0) -> Optional[dict]:
        try:
            return self.queue_classified.get(timeout=timeout)
        except Empty:
            return None

    def on_stage(self, stage: PipelineStage, callback: Callable):
        self._stage_callbacks[stage].append(callback)

    def on_progress(self, callback: Callable):
        self._progress_callbacks.append(callback)

    def on_result(self, callback: Callable):
        self._result_callbacks.append(callback)

    def set_stage(self, stage: PipelineStage, result: Optional[dict] = None):
        with self._lock:
            self.current_stage = stage
        for cb in self._stage_callbacks[stage]:
            try:
                cb(stage, result)
            except Exception as exc:
                logger.error("Stage callback error: %s", exc)

    def _notify_progress(self, stage: PipelineStage, percent: int):
        elapsed = (time.perf_counter() - (self.current_t0 or time.perf_counter())) * 1000
        for cb in self._progress_callbacks:
            try:
                cb(stage, percent, elapsed)
            except Exception as exc:
                logger.debug("Progress callback error: %s", exc)

    def notify_result(self, result: dict):
        for cb in self._result_callbacks:
            try:
                cb(result)
            except Exception as exc:
                logger.error("Result callback error: %s", exc)

    def _flush_queues(self):
        for q in [self.queue_raw, self.queue_preprocessed,
                  self.queue_segmented, self.queue_classified]:
            while True:
                try:
                    q.get_nowait()
                except Empty:
                    break

    def stop(self):
        self._stop_event.set()
        self._flush_queues()

    def is_stopped(self) -> bool:
        return self._stop_event.is_set()

    def reset(self):
        with self._lock:
            self.current_scan_id = None
            self.current_t0 = None
            self.current_stage = PipelineStage.IDLE
        self._flush_queues()
        self._stop_event.clear()

    def get_status(self) -> dict:
        with self._lock:
            return {
                "stage": self.current_stage.value,
                "scan_id": self.current_scan_id,
                "queue_sizes": {
                    "raw": self.queue_raw.qsize(),
                    "preprocessed": self.queue_preprocessed.qsize(),
                    "segmented": self.queue_segmented.qsize(),
                    "classified": self.queue_classified.qsize(),
                },
                "stopped": self._stop_event.is_set(),
            }


# Singleton pipeline instance
pipeline = SyncPipeline()
