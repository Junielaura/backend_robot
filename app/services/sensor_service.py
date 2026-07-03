from typing import List, Optional, Dict
from datetime import datetime, timedelta
from app.repositories import SensorRepository
from app.models.sensor_data import SensorData


class SensorService:
    def __init__(self):
        self.repo = SensorRepository()

    def record(self, session_id: str, data: Dict[str, Optional[float]]) -> SensorData:
        return self.repo.create(
            session_id=session_id,
            ph=data.get('ph'),
            temperature=data.get('temperature'),
            distance=data.get('distance'),
            pressure=data.get('pressure'),
        )

    def get_current(self, session_id: str) -> Optional[SensorData]:
        return self.repo.get_current(session_id)

    def get_history(self, session_id: str, minutes: int = 60) -> List[SensorData]:
        return self.repo.get_history(session_id, minutes)

    def get_latest_sessions(self, limit: int = 20) -> List[SensorData]:
        return self.repo.get_latest_per_session(limit)

    def get_stats(self, session_id: str) -> dict:
        history = self.repo.get_history(session_id, 1440)
        if not history:
            return {}
        ph_values = [s.ph for s in history if s.ph is not None]
        temp_values = [s.temperature for s in history if s.temperature is not None]
        dist_values = [s.distance for s in history if s.distance is not None]
        press_values = [s.pressure for s in history if s.pressure is not None]

        def stats(values):
            if not values:
                return None
            return {
                'min': round(min(values), 2),
                'max': round(max(values), 2),
                'avg': round(sum(values) / len(values), 2),
                'current': round(values[-1], 2),
            }

        return {
            'ph': stats(ph_values),
            'temperature': stats(temp_values),
            'distance': stats(dist_values),
            'pressure': stats(press_values),
            'record_count': len(history),
        }
