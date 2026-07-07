from celery import Celery
from celery.schedules import crontab

from app import create_app
from app.extensions import db
from app.models.system_health import SystemHealthLog, HealthCheck
from app.models.scan import ScanSession
from datetime import datetime, timezone, timedelta
import os


def make_celery(app=None):
    flask_app = app or create_app()
    celery = Celery(
        flask_app.import_name,
        backend=flask_app.config.get("CELERY_RESULT_BACKEND", "redis://localhost:6379/0"),
        broker=flask_app.config.get("CELERY_BROKER_URL", "redis://localhost:6379/0"),
    )
    celery.conf.update(flask_app.config)
    celery.conf.beat_schedule = {
        "system-health-check": {
            "task": "celery_schedule.check_system_health",
            "schedule": crontab(minute="*/5"),
        },
        "cleanup-old-data": {
            "task": "celery_schedule.cleanup_old_data",
            "schedule": crontab(hour="3", minute="0"),
        },
        "backup-database": {
            "task": "celery_schedule.backup_database",
            "schedule": crontab(hour="4", minute="0", day_of_week="0"),
        },
    }

    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with flask_app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask
    return celery


flask_app = create_app()
celery = make_celery(flask_app)


@celery.task(bind=True, max_retries=3, default_retry_delay=60)
def check_system_health(self):
    logs = []
    for component, check_fn in [
        ("postgresql", lambda: (db.session.execute(db.text("SELECT 1")), "ok")[1]),
        ("memory", lambda: HealthCheck._check() if hasattr(HealthCheck, '_check_memory') else "checking"),
        ("cpu", lambda: HealthCheck._check_cpu()),
        ("temperature", HealthCheck._check_temperature),
    ]:
        try:
            status = check_fn()
        except Exception as e:
            status = "error"
        log = SystemHealthLog(component=component, status=status)
        db.session.add(log)
        logs.append(log)

    try:
        import psutil
        cpu = psutil.cpu_percent(interval=0.5)
        mem = psutil.virtual_memory()
        disk = os.statvfs("/")
        free_bytes = disk.f_frsize * disk.f_bavail
        log = SystemHealthLog(component="system", status="ok",
                              cpu_percent=cpu, mem_percent=mem.percent,
                              disk_free_bytes=free_bytes)
        db.session.add(log)
    except ImportError:
        pass

    db.session.commit()
    return {"logged": len(logs) + 1}


@celery.task(bind=True, max_retries=2, default_retry_delay=300)
def cleanup_old_data(self):
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    deleted = ScanSession.query.filter(
        ScanSession.created_at < cutoff,
        ScanSession.status == "completed"
    ).delete(synchronize_session=False)
    deleted_health = SystemHealthLog.query.filter(
        SystemHealthLog.checked_at < datetime.now(timezone.utc) - timedelta(days=7)
    ).delete(synchronize_session=False)
    db.session.commit()
    return {"deleted_sessions": deleted, "deleted_health": deleted_health}


@celery.task(bind=True, max_retries=2, default_retry_delay=600)
def backup_database(self):
    import subprocess
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = os.environ.get("BACKUP_DIR", "/home/pi/backups")
    os.makedirs(backup_dir, exist_ok=True)
    db_url = os.environ.get("DATABASE_URL", "")
    parts = db_url.replace("postgresql://", "").split("@")
    user_pass, host_db = parts[0], parts[1] if len(parts) > 1 else "localhost:5432/dental_db"
    user, password = user_pass.split(":") if ":" in user_pass else (user_pass, "")
    host_port, dbname = host_db.split("/") if "/" in host_db else ("localhost:5432", "dental_db")
    host, port = host_port.split(":") if ":" in host_port else (host_port, "5432")
    backup_path = f"{backup_dir}/dental_db_{timestamp}.sql"
    env = os.environ.copy()
    if password:
        env["PGPASSWORD"] = password
    result = subprocess.run(
        ["pg_dump", "-h", host, "-p", port, "-U", user, "-d", dbname, "-f", backup_path],
        env=env, capture_output=True, text=True, timeout=300
    )
    if result.returncode != 0:
        raise RuntimeError(f"Backup failed: {result.stderr}")

    import gzip
    with open(backup_path, "rb") as f_in:
        with gzip.open(f"{backup_path}.gz", "wb") as f_out:
            f_out.writelines(f_in)
    os.remove(backup_path)
    return {"path": f"{backup_path}.gz", "size_kb": os.path.getsize(f"{backup_path}.gz") // 1024}