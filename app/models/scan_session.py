from app.extensions import db
from datetime import datetime, timezone


class ScanSession(db.Model):
    __tablename__ = "scan_sessions"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(20), default="active")
    started_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    ended_at = db.Column(db.DateTime, nullable=True)
    raspberry_pi_id = db.Column(db.String(64), nullable=True)

    captures = db.relationship("ScanCapture", backref="session", lazy="dynamic", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "user_id": self.user_id,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "raspberry_pi_id": self.raspberry_pi_id,
            "captures_count": self.captures.count(),
        }


class ScanCapture(db.Model):
    __tablename__ = "scan_captures"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("scan_sessions.id"), nullable=False)
    original_path = db.Column(db.String(512), nullable=False)
    enhanced_path = db.Column(db.String(512), nullable=True)
    thumbnail_path = db.Column(db.String(512), nullable=True)
    quality_score = db.Column(db.Float, default=0.0)
    quality_blur = db.Column(db.Float, default=0.0)
    quality_brightness = db.Column(db.Float, default=0.0)
    quality_contrast = db.Column(db.Float, default=0.0)
    quality_noise = db.Column(db.Float, default=0.0)
    quality_motion = db.Column(db.Float, default=0.0)
    quality_glare = db.Column(db.Float, default=0.0)
    width = db.Column(db.Integer, default=0)
    height = db.Column(db.Integer, default=0)
    captured_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    result = db.relationship("ScanResult", uselist=False, backref="capture", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "session_id": self.session_id,
            "original_url": f"/api/images/scan/{self.id}/original" if self.original_path else None,
            "enhanced_url": f"/api/images/scan/{self.id}/enhanced" if self.enhanced_path else None,
            "thumbnail_url": f"/api/images/scan/{self.id}/thumbnail" if self.thumbnail_path else None,
            "quality_score": self.quality_score,
            "quality": {
                "blur": self.quality_blur,
                "brightness": self.quality_brightness,
                "contrast": self.quality_contrast,
                "noise": self.quality_noise,
                "motion": self.quality_motion,
                "glare": self.quality_glare,
            },
            "width": self.width,
            "height": self.height,
            "captured_at": self.captured_at.isoformat() if self.captured_at else None,
        }


class ScanResult(db.Model):
    __tablename__ = "scan_results"

    id = db.Column(db.Integer, primary_key=True)
    capture_id = db.Column(db.Integer, db.ForeignKey("scan_captures.id"), nullable=False, unique=True)
    maladie = db.Column(db.String(64), nullable=True)
    confidence = db.Column(db.Float, default=0.0)
    all_scores = db.Column(db.JSON, nullable=True)
    model_version = db.Column(db.String(64), nullable=True)
    analysis_time_ms = db.Column(db.Integer, default=0)
    risk_score = db.Column(db.JSON, nullable=True)
    xai_data = db.Column(db.JSON, nullable=True)
    history_data = db.Column(db.JSON, nullable=True)
    recommendations_data = db.Column(db.JSON, nullable=True)
    sensor_snapshot = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "capture_id": self.capture_id,
            "maladie": self.maladie,
            "confidence": self.confidence,
            "all_scores": self.all_scores or {},
            "model_version": self.model_version,
            "analysis_time_ms": self.analysis_time_ms,
            "risk_score": self.risk_score,
            "xai": self.xai_data,
            "history": self.history_data,
            "recommendations": self.recommendations_data,
            "sensor_snapshot": self.sensor_snapshot,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
