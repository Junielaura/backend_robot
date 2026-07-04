"""
Circular buffer manager for real-time sensor data.
Thread-safe, time-windowed, with averaging and alert detection.
"""
import time
import logging
import threading
from collections import deque
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class CircularSensorBuffer:
    def __init__(self, maxlen: int = 1000, window_seconds: float = 30.0):
        self.buffer = deque(maxlen=maxlen)
        self.lock = threading.Lock()
        self.window = window_seconds
        self._callbacks: list[Callable] = []

    def push(self, data: dict):
        now = time.time()
        entry = {**data, "_received_at": now}
        with self.lock:
            self.buffer.append(entry)
            cutoff = now - self.window
            while self.buffer and self.buffer[0].get("_received_at", 0) < cutoff:
                self.buffer.popleft()
        for cb in self._callbacks:
            try:
                cb(entry)
            except Exception as exc:
                logger.debug("Buffer callback error: %s", exc)

    def on_data(self, callback: Callable):
        self._callbacks.append(callback)

    def get_latest(self, key: Optional[str] = None) -> Any:
        with self.lock:
            if not self.buffer:
                return None
            latest = self.buffer[-1]
            return latest.get(key) if key else latest

    def get_window(self, seconds: float = 10.0) -> list:
        cutoff = time.time() - seconds
        with self.lock:
            return [d for d in self.buffer if d.get("_received_at", 0) > cutoff]

    def get_average(self, key: str, seconds: float = 10.0) -> Optional[float]:
        window = self.get_window(seconds)
        values = [d[key] for d in window if key in d and d[key] is not None]
        if not values:
            return None
        return round(sum(values) / len(values), 2)

    def get_stats(self, keys: Optional[list[str]] = None) -> dict:
        window = self.get_window(10.0)
        if not window:
            return {}
        stats = {}
        for key in (keys or ["ph", "temperature", "distance", "pressure", "humidity"]):
            values = [d[key] for d in window if key in d and d[key] is not None]
            if values:
                stats[key] = {
                    "min": round(min(values), 2),
                    "max": round(max(values), 2),
                    "avg": round(sum(values) / len(values), 2),
                    "current": round(values[-1], 2),
                    "count": len(values),
                }
            else:
                stats[key] = None
        return stats

    def reset(self):
        with self.lock:
            self.buffer.clear()

    def __len__(self):
        with self.lock:
            return len(self.buffer)


class AlertDetector:
    def __init__(self):
        self.thresholds: dict[str, dict] = {
            "ph": {"min": 5.5, "max": 8.0, "critical_min": 4.0, "critical_max": 10.0},
            "temperature": {"min": 35.0, "max": 37.8, "critical_max": 39.5},
            "distance": {"min": 10, "max": 40, "critical_min": 5, "critical_max": 45},
            "pressure": {"max": 2.0, "critical_max": 4.0},
            "humidity": {"max": 85, "critical_max": 95},
        }
        self._last_alerts: dict[str, float] = {}

    def check(self, data: dict) -> list[dict]:
        alerts = []
        now = time.time()
        for key, thresh in self.thresholds.items():
            value = data.get(key)
            if value is None:
                continue
            source = f"{key}_sensor"
            severity = None
            message = None
            if "critical_max" in thresh and value > thresh["critical_max"]:
                severity = "critical"
                message = f"{key.capitalize()} critique: {value} (max: {thresh['critical_max']})"
            elif "critical_min" in thresh and value < thresh["critical_min"]:
                severity = "critical"
                message = f"{key.capitalize()} critique: {value} (min: {thresh['critical_min']})"
            elif "max" in thresh and value > thresh["max"]:
                severity = "warning"
                message = f"{key.capitalize()} élevé: {value} (max: {thresh['max']})"
            elif "min" in thresh and value < thresh["min"]:
                severity = "warning"
                message = f"{key.capitalize()} bas: {value} (min: {thresh['min']})"

            if severity and message:
                if source not in self._last_alerts or (now - self._last_alerts[source]) > 5:
                    alerts.append({
                        "type": "alert",
                        "source": source,
                        "severity": severity,
                        "message": message,
                        "current_value": value,
                        "threshold": thresh,
                        "timestamp": now,
                    })
                    self._last_alerts[source] = now
        return alerts


# Singleton instances
sensor_buffer = CircularSensorBuffer()
alert_detector = AlertDetector()
