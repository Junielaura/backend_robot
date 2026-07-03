import serial
import time
import threading
from typing import Optional, Dict, Callable
from raspberry.config import SERIAL_PORT, BAUD_RATE, TIMEOUT, ARDUINO_COMMANDS


class SerialCommunication:
    def __init__(self, port: str = SERIAL_PORT, baud_rate: int = BAUD_RATE):
        self.port = port
        self.baud_rate = baud_rate
        self.serial: Optional[serial.Serial] = None
        self._running = False
        self._lock = threading.Lock()
        self._listeners: Dict[str, Callable] = {}

    def connect(self) -> bool:
        try:
            self.serial = serial.Serial(
                port=self.port,
                baudrate=self.baud_rate,
                timeout=TIMEOUT,
                write_timeout=TIMEOUT,
            )
            time.sleep(2)
            return True
        except serial.SerialException as e:
            print(f"Erreur de connexion série: {e}")
            return False

    def disconnect(self):
        self._running = False
        if self.serial and self.serial.is_open:
            self.serial.close()

    def send_command(self, command: bytes) -> bool:
        if not self.serial or not self.serial.is_open:
            return False
        with self._lock:
            try:
                self.serial.write(command)
                return True
            except serial.SerialException as e:
                print(f"Erreur d'envoi: {e}")
                return False

    def read_line(self) -> Optional[str]:
        if not self.serial or not self.serial.is_open:
            return None
        try:
            line = self.serial.readline().decode('utf-8').strip()
            return line if line else None
        except Exception as e:
            print(f"Erreur de lecture: {e}")
            return None

    def read_all_sensors(self) -> Optional[Dict[str, float]]:
        if not self.send_command(ARDUINO_COMMANDS['READ_ALL']):
            return None
        time.sleep(0.5)
        line = self.read_line()
        if not line:
            return None
        try:
            parts = line.split(',')
            if len(parts) >= 4:
                return {
                    'ph': float(parts[0]),
                    'temperature': float(parts[1]),
                    'distance': float(parts[2]),
                    'pressure': float(parts[3]),
                }
        except (ValueError, IndexError):
            return None
        return None

    def start_continuous_read(self, callback: Callable, interval: float = 1.0):
        self._running = True

        def _loop():
            while self._running:
                data = self.read_all_sensors()
                if data:
                    callback(data)
                time.sleep(interval)

        thread = threading.Thread(target=_loop, daemon=True)
        thread.start()

    def stop_continuous_read(self):
        self._running = False
