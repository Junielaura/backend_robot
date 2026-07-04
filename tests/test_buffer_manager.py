import time
import pytest
from app.services.buffer_manager import CircularSensorBuffer, AlertDetector


class TestCircularSensorBuffer:
    def test_push_and_get_latest(self):
        buf = CircularSensorBuffer(maxlen=10, window_seconds=60)
        buf.push({"ph": 7.0, "temperature": 36.5})
        buf.push({"ph": 7.1, "temperature": 36.6})

        latest = buf.get_latest()
        assert latest["ph"] == 7.1
        assert latest["temperature"] == 36.6

    def test_get_latest_by_key(self):
        buf = CircularSensorBuffer(maxlen=10, window_seconds=60)
        buf.push({"ph": 7.2})
        assert buf.get_latest("ph") == 7.2

    def test_get_latest_empty(self):
        buf = CircularSensorBuffer(maxlen=10, window_seconds=60)
        assert buf.get_latest() is None
        assert buf.get_latest("ph") is None

    def test_maxlen(self):
        buf = CircularSensorBuffer(maxlen=3, window_seconds=60)
        for i in range(5):
            buf.push({"value": i})
        assert len(buf) == 3
        assert buf.get_latest("value") == 4

    def test_window_expiry(self):
        buf = CircularSensorBuffer(maxlen=100, window_seconds=0.1)
        for _ in range(10):
            buf.push({"value": 1})
        assert len(buf) == 10

        time.sleep(0.15)
        buf.push({"value": 2})
        assert len(buf) == 1

    def test_get_window(self):
        buf = CircularSensorBuffer(maxlen=100, window_seconds=60)
        for i in range(5):
            buf.push({"value": i})
        window = buf.get_window(seconds=60)
        assert len(window) == 5

    def test_get_average(self):
        buf = CircularSensorBuffer(maxlen=100, window_seconds=60)
        for val in [10, 20, 30]:
            buf.push({"value": val})
        avg = buf.get_average("value", seconds=60)
        assert avg == 20.0

    def test_get_average_no_data(self):
        buf = CircularSensorBuffer(maxlen=100, window_seconds=60)
        assert buf.get_average("value") is None

    def test_get_stats(self):
        buf = CircularSensorBuffer(maxlen=100, window_seconds=60)
        buf.push({"ph": 7.0, "temperature": 36.0})
        buf.push({"ph": 7.2, "temperature": 36.5})

        stats = buf.get_stats(["ph", "temperature"])
        assert stats["ph"]["min"] == 7.0
        assert stats["ph"]["max"] == 7.2
        assert stats["ph"]["avg"] == 7.1
        assert stats["ph"]["current"] == 7.2
        assert stats["temperature"]["avg"] == 36.25

    def test_reset(self):
        buf = CircularSensorBuffer(maxlen=100, window_seconds=60)
        buf.push({"ph": 7.0})
        buf.reset()
        assert len(buf) == 0

    def test_callback(self):
        buf = CircularSensorBuffer(maxlen=100, window_seconds=60)
        received = []

        def cb(data):
            received.append(data["ph"])

        buf.on_data(cb)
        buf.push({"ph": 7.0})
        buf.push({"ph": 7.1})

        assert received == [7.0, 7.1]

    def test_callback_error_does_not_break(self):
        buf = CircularSensorBuffer(maxlen=100, window_seconds=60)

        def failing_cb(data):
            raise ValueError("callback error")

        buf.on_data(failing_cb)
        buf.push({"ph": 7.0})
        assert len(buf) == 1


class TestAlertDetector:
    def test_no_alert_normal_values(self):
        detector = AlertDetector()
        alerts = detector.check({"ph": 7.0, "temperature": 36.5})
        assert alerts == []

    def test_warning_high_ph(self):
        detector = AlertDetector()
        alerts = detector.check({"ph": 8.5})
        assert len(alerts) == 1
        assert alerts[0]["severity"] == "warning"
        assert "ph" in alerts[0]["source"]

    def test_warning_low_ph(self):
        detector = AlertDetector()
        alerts = detector.check({"ph": 5.0})
        assert len(alerts) == 1
        assert alerts[0]["severity"] == "warning"

    def test_critical_ph(self):
        detector = AlertDetector()
        alerts = detector.check({"ph": 11.0})
        assert len(alerts) == 1
        assert alerts[0]["severity"] == "critical"

    def test_warning_high_temperature(self):
        detector = AlertDetector()
        alerts = detector.check({"temperature": 38.5})
        assert len(alerts) == 1
        assert alerts[0]["severity"] == "warning"

    def test_critical_temperature(self):
        detector = AlertDetector()
        alerts = detector.check({"temperature": 40.0})
        assert len(alerts) == 1
        assert alerts[0]["severity"] == "critical"

    def test_warning_low_distance(self):
        detector = AlertDetector()
        alerts = detector.check({"distance": 8})
        assert len(alerts) == 1
        assert alerts[0]["severity"] == "warning"

    def test_warning_high_humidity(self):
        detector = AlertDetector()
        alerts = detector.check({"humidity": 90})
        assert len(alerts) == 1
        assert alerts[0]["severity"] == "warning"

    def test_critical_humidity(self):
        detector = AlertDetector()
        alerts = detector.check({"humidity": 98})
        assert len(alerts) == 1
        assert alerts[0]["severity"] == "critical"

    def test_multiple_alerts(self):
        detector = AlertDetector()
        alerts = detector.check({"ph": 4.0, "temperature": 40.0, "humidity": 96})
        assert len(alerts) == 3

    def test_throttle_same_alert(self):
        detector = AlertDetector()
        detector.check({"ph": 9.0})
        alerts = detector.check({"ph": 9.1})
        assert len(alerts) == 0

    def test_unknown_key_no_alert(self):
        detector = AlertDetector()
        alerts = detector.check({"unknown": 999})
        assert alerts == []
