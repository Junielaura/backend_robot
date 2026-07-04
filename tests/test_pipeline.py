import time
import pytest
from app.ai.pipeline import SyncPipeline, PipelineStage


class TestSyncPipeline:
    def test_initial_state(self):
        pipe = SyncPipeline()
        status = pipe.get_status()
        assert status["stage"] == "idle"
        assert status["scan_id"] is None
        assert status["stopped"] is False
        assert all(v == 0 for v in status["queue_sizes"].values())

    def test_push_frame(self):
        pipe = SyncPipeline()
        pipe.push_frame(b"frame_data", scan_id="scan_1", t0=time.perf_counter())
        assert pipe.queue_raw.qsize() == 1
        data = pipe.get_raw_frame(timeout=0.1)
        assert data is not None
        assert data["frame"] == b"frame_data"
        assert data["scan_id"] == "scan_1"

    def test_queue_overflow(self):
        pipe = SyncPipeline(max_queue_size=2)
        for i in range(5):
            pipe.push_frame(b"frame", scan_id="scan_1", t0=time.perf_counter())
        assert pipe.queue_raw.qsize() == 2

    def test_stage_transitions(self):
        pipe = SyncPipeline()
        stages = []

        def track_stage(stage, result):
            stages.append(stage)

        pipe.on_progress(track_stage)

        pipe.set_stage(PipelineStage.FRAME_ACQUISITION)
        assert pipe.current_stage == PipelineStage.FRAME_ACQUISITION

        pipe.set_stage(PipelineStage.PREPROCESSING)
        assert pipe.current_stage == PipelineStage.PREPROCESSING

        pipe.set_stage(PipelineStage.COMPLETED)
        assert pipe.current_stage == PipelineStage.COMPLETED

    def test_flush_on_new_scan(self):
        pipe = SyncPipeline()
        pipe.push_frame(b"old", scan_id="scan_1", t0=time.perf_counter())
        pipe.push_frame(b"new", scan_id="scan_2", t0=time.perf_counter())
        assert pipe.current_scan_id == "scan_2"
        assert pipe.queue_raw.qsize() <= 2

    def test_stop(self):
        pipe = SyncPipeline()
        assert pipe.is_stopped() is False
        pipe.stop()
        assert pipe.is_stopped() is True
        assert pipe.get_status()["stopped"] is True

    def test_reset(self):
        pipe = SyncPipeline()
        pipe.push_frame(b"data", scan_id="scan_1", t0=time.perf_counter())
        pipe.set_stage(PipelineStage.CLASSIFICATION)
        pipe.reset()
        assert pipe.current_stage == PipelineStage.IDLE
        assert pipe.current_scan_id is None
        assert pipe.queue_raw.qsize() == 0

    def test_full_pipeline_flow(self):
        pipe = SyncPipeline()
        pipe.push_frame(b"raw1", scan_id="scan_1", t0=time.perf_counter())
        frame = pipe.get_raw_frame(timeout=0.1)
        assert frame is not None

        pipe.push_preprocessed({"frame_id": "p1"})
        pp = pipe.get_preprocessed(timeout=0.1)
        assert pp["frame_id"] == "p1"

        pipe.push_segmented({"frame_id": "s1"})
        seg = pipe.get_segmented(timeout=0.1)
        assert seg["frame_id"] == "s1"

        pipe.push_classified({"disease": "carie", "confidence": 0.95})
        cls = pipe.get_classified(timeout=0.1)
        assert cls["disease"] == "carie"

    def test_empty_queues_timeout(self):
        pipe = SyncPipeline()
        assert pipe.get_raw_frame(timeout=0.05) is None
        assert pipe.get_preprocessed(timeout=0.05) is None
        assert pipe.get_segmented(timeout=0.05) is None
        assert pipe.get_classified(timeout=0.05) is None

    def test_stage_callbacks(self):
        pipe = SyncPipeline()
        received = []

        def on_stage(stage, result):
            received.append((stage, result))

        pipe.on_stage(PipelineStage.SEGMENTATION, on_stage)
        pipe.set_stage(PipelineStage.SEGMENTATION, {"teeth": 8})

        assert len(received) == 1
        assert received[0][0] == PipelineStage.SEGMENTATION
        assert received[0][1] == {"teeth": 8}

    def test_result_callbacks(self):
        pipe = SyncPipeline()
        received = []

        def on_result(result):
            received.append(result)

        pipe.on_result(on_result)
        pipe.notify_result({"disease": "carie"})

        assert len(received) == 1
        assert received[0]["disease"] == "carie"
