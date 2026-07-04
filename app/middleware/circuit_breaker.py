"""
Circuit breaker pattern for external service resilience.
Prevents cascading failures when Redis, PostgreSQL, or RPi services are down.
"""
import time
import logging
import threading
from enum import Enum
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        half_open_max_calls: int = 3,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        self.state = CircuitState.CLOSED
        self.failures = 0
        self.last_failure_time = 0.0
        self.half_open_calls = 0
        self._lock = threading.Lock()
        self._last_error: Optional[str] = None

    def __call__(self, func: Callable, *args: Any, **kwargs: Any) -> Any:
        return self.call(func, *args, **kwargs)

    def call(self, func: Callable, *args: Any, **kwargs: Any) -> Any:
        with self._lock:
            if self.state == CircuitState.OPEN:
                if time.time() - self.last_failure_time > self.recovery_timeout:
                    logger.info("Circuit %s → half-open (recovery timeout expired)", self.name)
                    self.state = CircuitState.HALF_OPEN
                    self.half_open_calls = 0
                else:
                    raise CircuitBreakerOpenError(
                        f"Circuit '{self.name}' is open. "
                        f"Retry in {int(self.recovery_timeout - (time.time() - self.last_failure_time))}s."
                    )

            if self.state == CircuitState.HALF_OPEN:
                if self.half_open_calls >= self.half_open_max_calls:
                    raise CircuitBreakerOpenError(
                        f"Circuit '{self.name}' half-open: max probe calls reached"
                    )
                self.half_open_calls += 1

        try:
            result = func(*args, **kwargs)
            with self._lock:
                if self.state == CircuitState.HALF_OPEN:
                    logger.info("Circuit %s → closed (probe succeeded)", self.name)
                    self.state = CircuitState.CLOSED
                    self.failures = 0
                elif self.state == CircuitState.CLOSED and self.failures > 0:
                    self.failures = max(0, self.failures - 1)
            return result
        except Exception as exc:
            with self._lock:
                self.failures += 1
                self.last_failure_time = time.time()
                self._last_error = str(exc)[:200]
                if self.failures >= self.failure_threshold:
                    logger.warning(
                        "Circuit %s → open (%d failures, last: %s)",
                        self.name, self.failures, self._last_error,
                    )
                    self.state = CircuitState.OPEN
                elif self.state == CircuitState.HALF_OPEN:
                    logger.warning(
                        "Circuit %s → open (probe failed: %s)",
                        self.name, self._last_error,
                    )
                    self.state = CircuitState.OPEN
            raise

    def reset(self):
        with self._lock:
            self.state = CircuitState.CLOSED
            self.failures = 0
            self.last_failure_time = 0.0
            self.half_open_calls = 0
            self._last_error = None
        logger.info("Circuit %s manually reset", self.name)

    def get_state(self) -> dict:
        with self._lock:
            return {
                "name": self.name,
                "state": self.state.value,
                "failures": self.failures,
                "failure_threshold": self.failure_threshold,
                "recovery_timeout": self.recovery_timeout,
                "last_error": self._last_error,
                "seconds_until_retry": max(
                    0, self.recovery_timeout - (time.time() - self.last_failure_time)
                ) if self.state == CircuitState.OPEN else 0,
            }


class CircuitBreakerOpenError(Exception):
    pass


# Named circuit breakers registry
_circuits: dict[str, CircuitBreaker] = {}
_circuits_lock = threading.Lock()


def get_circuit(name: str, **kwargs) -> CircuitBreaker:
    with _circuits_lock:
        if name not in _circuits:
            _circuits[name] = CircuitBreaker(name=name, **kwargs)
        return _circuits[name]


def get_all_circuit_states() -> dict:
    with _circuits_lock:
        return {name: cb.get_state() for name, cb in _circuits.items()}
