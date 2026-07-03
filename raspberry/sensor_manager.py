from typing import Optional, Dict, List
from datetime import datetime
import json
import requests
from raspberry.serial_comm import SerialCommunication
from raspberry.config import (
    PH_MIN, PH_MAX, TEMPERATURE_MIN, TEMPERATURE_MAX,
    DISTANCE_MIN, DISTANCE_MAX, PRESSURE_MIN, PRESSURE_MAX,
    SENSOR_READ_INTERVAL, UPLOAD_INTERVAL,
)


class SensorManager:
    def __init__(self, api_base_url: str = 'http://localhost:5000/api'):
        self.serial = SerialCommunication()
        self.api_base_url = api_base_url
        self.session_id: Optional[str] = None
        self._buffer: List[Dict] = []

    def start_session(self) -> Optional[str]:
        try:
            resp = requests.post(f'{self.api_base_url}/monitoring/session/start', json={})
            if resp.status_code == 200:
                data = resp.json()
                self.session_id = data['session_id']
                return self.session_id
        except requests.RequestException as e:
            print(f"Erreur API session: {e}")
        return None

    def stop_session(self):
        if self.session_id:
            try:
                requests.post(f'{self.api_base_url}/monitoring/session/stop',
                              json={'session_id': self.session_id})
            except requests.RequestException:
                pass
        self._flush_buffer()
        self.session_id = None

    def validate_data(self, data: Dict[str, float]) -> bool:
        if 'ph' in data and data['ph'] is not None:
            if data['ph'] < PH_MIN or data['ph'] > PH_MAX:
                return False
        if 'temperature' in data and data['temperature'] is not None:
            if data['temperature'] < TEMPERATURE_MIN or data['temperature'] > TEMPERATURE_MAX:
                return False
        if 'distance' in data and data['distance'] is not None:
            if data['distance'] < DISTANCE_MIN or data['distance'] > DISTANCE_MAX:
                return False
        if 'pressure' in data and data['pressure'] is not None:
            if data['pressure'] < PRESSURE_MIN or data['pressure'] > PRESSURE_MAX:
                return False
        return True

    def on_sensor_data(self, data: Dict[str, float]):
        if not self.validate_data(data):
            return
        self._buffer.append({
            **data,
            'session_id': self.session_id,
            'recorded_at': datetime.utcnow().isoformat(),
        })

    def _flush_buffer(self):
        if not self._buffer:
            return
        try:
            for record in self._buffer:
                resp = requests.post(f'{self.api_base_url}/monitoring/record', json=record)
                if resp.status_code != 201:
                    print(f"Erreur envoi donnée: {resp.status_code}")
        except requests.RequestException as e:
            print(f"Erreur API: {e}")
        self._buffer = []

    def run(self):
        print("Connexion à l'Arduino...")
        if not self.serial.connect():
            print("Échec de connexion série")
            return

        print("Démarrage session...")
        session = self.start_session()
        if not session:
            print("Échec création session")
            return

        print(f"Session démarrée: {session}")
        print("Acquisition des données capteurs...")

        try:
            self.serial.start_continuous_read(
                callback=self.on_sensor_data,
                interval=SENSOR_READ_INTERVAL,
            )

            import time
            while True:
                time.sleep(UPLOAD_INTERVAL)
                self._flush_buffer()

        except KeyboardInterrupt:
            print("\nArrêt...")
        finally:
            self.stop_session()
            self.serial.stop_continuous_read()
            self.serial.disconnect()
            print("Session terminée")


if __name__ == '__main__':
    manager = SensorManager()
    manager.run()
