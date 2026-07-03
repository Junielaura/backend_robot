import cv2
import os
import uuid
import time
import threading
from typing import Optional, Callable


class CameraManager:
    def __init__(self, camera_id: int = 0, resolution: tuple = (640, 480)):
        self.camera_id = camera_id
        self.resolution = resolution
        self.cap: Optional[cv2.VideoCapture] = None
        self._running = False
        self._current_frame = None

    def open(self) -> bool:
        self.cap = cv2.VideoCapture(self.camera_id)
        if not self.cap.isOpened():
            return False
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
        return True

    def close(self):
        self._running = False
        if self.cap:
            self.cap.release()

    def capture_frame(self) -> Optional[bytes]:
        if not self.cap or not self.cap.isOpened():
            return None
        ret, frame = self.cap.read()
        if not ret:
            return None
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        return buffer.tobytes()

    def capture_to_file(self, output_dir: str) -> Optional[str]:
        frame_data = self.capture_frame()
        if not frame_data:
            return None
        filename = f"capture_{uuid.uuid4().hex}.jpg"
        filepath = os.path.join(output_dir, filename)
        os.makedirs(output_dir, exist_ok=True)
        with open(filepath, 'wb') as f:
            f.write(frame_data)
        return filepath

    def start_live_preview(self, callback: Callable, interval: float = 0.1):
        self._running = True

        def _loop():
            while self._running:
                frame = self.capture_frame()
                if frame:
                    callback(frame)
                    self._current_frame = frame
                time.sleep(interval)

        thread = threading.Thread(target=_loop, daemon=True)
        thread.start()

    def stop_live_preview(self):
        self._running = False

    def get_current_frame(self) -> Optional[bytes]:
        return self._current_frame
