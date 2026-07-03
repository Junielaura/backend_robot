from datetime import datetime
from app.extensions import db


class DiagnosticImage(db.Model):
    __tablename__ = 'diagnostic_images'

    id = db.Column(db.Integer, primary_key=True)
    diagnostic_id = db.Column(db.Integer, db.ForeignKey('diagnostics.id'), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    original_name = db.Column(db.String(255), nullable=False)
    path = db.Column(db.String(500), nullable=False)
    thumbnail_path = db.Column(db.String(500), nullable=True)
    mime_type = db.Column(db.String(50), nullable=False)
    size_bytes = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'diagnostic_id': self.diagnostic_id,
            'filename': self.filename,
            'original_name': self.original_name,
            'path': self.path,
            'thumbnail_path': self.thumbnail_path,
            'mime_type': self.mime_type,
            'size_bytes': self.size_bytes,
            'created_at': self.created_at.isoformat(),
        }

    def __repr__(self):
        return f'<DiagnosticImage {self.filename}>'
