from app.extensions import db
from datetime import datetime, timezone


class SystemHealthLog(db.Model):
    __tablename__ = "system_health_log"

    id = db.Column(db.Integer, primary_key=True)
    component = db.Column(db.String(64), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False)
    cpu_percent = db.Column(db.Float, nullable=True)
    temp_celsius = db.Column(db.Float, nullable=True)
    mem_percent = db.Column(db.Float, nullable=True)
    disk_free_bytes = db.Column(db.BigInteger, nullable=True)
    fps_current = db.Column(db.Float, nullable=True)
    inference_time_ms = db.Column(db.Float, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    checked_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "component": self.component,
            "status": self.status,
            "cpu_percent": self.cpu_percent,
            "temp_celsius": self.temp_celsius,
            "mem_percent": self.mem_percent,
            "disk_free_bytes": self.disk_free_bytes,
            "fps_current": self.fps_current,
            "inference_time_ms": self.inference_time_ms,
            "error_message": self.error_message,
            "checked_at": self.checked_at.isoformat() if self.checked_at else None,
        }


class SystemHealthCheck:
    @staticmethod
    def run_all():
        results = {}
        import os, time
        disk = os.statvfs("/")
        free_bytes = disk.f_frsize * disk.f_bavail

        logs = {}
        for component, check_fn in [
            ("postgresql", HealthCheck._check_postgres),
            ("redis", HealthCheck._check_redis),
            ("disk", lambda: "ok" if free_bytes > 500 * 1024 * 1024 else "low_space"),
            ("memory", HealthCheck._check_memory),
            ("cpu", HealthCheck._check_cpu),
            ("temperature", HealthCheck._check_temperature),
        ]:
            try:
                status = check_fn()
                logs[component] = {"status": status}
            except Exception as e:
                status = "error"
                logs[component] = {"status": "error", "error": str(e)}

        return logs


class HealthCheck:
    @staticmethod
    def _check_postgres():
        from app.extensions import db
        db.session.execute(db.text("SELECT 1"))
        return "ok"

    @staticmethod
    def _check_redis():
        import os
        redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
        try:
            import redis as redis_client
            r = redis_client.from_url(redis_url, socket_timeout=2)
            r.ping()
            return "ok"
        except Exception:
            return "disconnected"

    @staticmethod
    def _check_memory():
        try:
            import psutil
            mem = psutil.virtual_memory()
            if mem.percent > 90:
                return "critical"
            if mem.percent > 80:
                return "warning"
            return "ok"
        except ImportError:
            return "checking"

    @staticmethod
    def _check_cpu():
        try:
            import psutil
            cpu = psutil.cpu_percent(interval=0.5)
            if cpu > 90:
                return "critical"
            if cpu > 80:
                return "warning"
            return "ok"
        except ImportError:
            return "checking"

    @staticmethod
    def _check_temperature():
        try:
            with open("/sys/class/thermal/thermal_zone0/temp") as f:
                temp = int(f.read().strip()) / 1000
            if temp > 80:
                return "critical"
            if temp > 70:
                return "warning"
            return "ok"
        except FileNotFoundError:
            return "checking"