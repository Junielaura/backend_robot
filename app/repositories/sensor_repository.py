from typing import List, Optional
from datetime import datetime, timedelta
from app.models.sensor_data import SensorData
from app.repositories.base import BaseRepository


class SensorRepository(BaseRepository):
    def __init__(self):
        super().__init__(SensorData)

    def get_current(self, session_id: str) -> Optional[SensorData]:
        return SensorData.query.filter_by(session_id=session_id).order_by(SensorData.recorded_at.desc()).first()

    def get_history(self, session_id: str, minutes: int = 60) -> List[SensorData]:
        since = datetime.utcnow() - timedelta(minutes=minutes)
        return SensorData.query.filter(
            SensorData.session_id == session_id,
            SensorData.recorded_at >= since
        ).order_by(SensorData.recorded_at.asc()).all()

    def get_latest_per_session(self, limit: int = 20) -> List[SensorData]:
        subquery = SensorData.query.with_entities(
            SensorData.session_id,
            SensorData.recorded_at
        ).distinct(SensorData.session_id).order_by(
            SensorData.session_id,
            SensorData.recorded_at.desc()
        ).subquery()

        return SensorData.query.join(
            subquery,
            SensorData.session_id == subquery.c.session_id
        ).order_by(SensorData.recorded_at.desc()).limit(limit).all()
