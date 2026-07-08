from datetime import datetime
from app.extensions import db


class SensorData(db.Model):
    __tablename__ = 'sensor_data'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(36), nullable=False, index=True)
    ph = db.Column(db.Float, nullable=True)
    temperature = db.Column(db.Float, nullable=True)
    distance = db.Column(db.Float, nullable=True)
    pressure = db.Column(db.Float, nullable=True)
    humidity = db.Column(db.Float, nullable=True)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'session_id': self.session_id,
            'ph': self.ph,
            'temperature': self.temperature,
            'distance': self.distance,
            'pressure': self.pressure,
            'humidity': self.humidity,
            'recorded_at': self.recorded_at.isoformat(),
        }

    def __repr__(self):
        return f'<SensorData session={self.session_id} at={self.recorded_at}>'
