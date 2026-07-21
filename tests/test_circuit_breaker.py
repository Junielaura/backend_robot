import time
import pytest
from app.middleware.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError, CircuitState


class TestCircuitBreaker:
    def test_initial_state(self):
        cb = CircuitBreaker("test")
        assert cb.state == CircuitState.CLOSED
        assert cb.failures == 0

    def test_successful_call(self):
        cb = CircuitBreaker("test")
        result = cb.call(lambda: "ok")
        assert result == "ok"
        assert cb.state == CircuitState.CLOSED

    def test_failure_opens_circuit(self):
        cb = CircuitBreaker("test", failure_threshold=3, recovery_timeout=60)

        def fail():
            raise ValueError("boom")

        for _ in range(3):
            with pytest.raises(ValueError):
                cb.call(fail)

        assert cb.state == CircuitState.OPEN
        assert cb.failures == 3

    def test_open_circuit_raises(self):
        cb = CircuitBreaker("test", failure_threshold=1, recovery_timeout=60)

        def fail():
            raise ValueError("boom")

        with pytest.raises(ValueError):
            cb.call(fail)

        with pytest.raises(CircuitBreakerOpenError):
            cb.call(fail)

    def test_half_open_after_timeout(self):
        cb = CircuitBreaker("test", failure_threshold=1, recovery_timeout=0.05)

        def fail():
            raise ValueError("boom")

        def succeed():
            return "recovered"

        with pytest.raises(ValueError):
            cb.call(fail)
        assert cb.state == CircuitState.OPEN

        time.sleep(0.06)
        result = cb.call(succeed)
        assert result == "recovered"
        assert cb.state == CircuitState.CLOSED
        assert cb.failures == 0

    def test_half_open_max_calls(self):
        cb = CircuitBreaker("test", failure_threshold=1, recovery_timeout=0.1, half_open_max_calls=1)

        def fail():
            raise ValueError("boom")

        with pytest.raises(ValueError):
            cb.call(fail)

        time.sleep(0.15)
        # Transition to HALF_OPEN happens lazily on the next call (recovery timeout elapsed)
        assert cb.state == CircuitState.OPEN

        # First probe call transitions to HALF_OPEN, executes, fails → re-opens (raises original error)
        with pytest.raises(ValueError):
            cb.call(fail)
        assert cb.state == CircuitState.OPEN

        # A second probe is blocked because half_open_max_calls (1) is exhausted
        with pytest.raises(CircuitBreakerOpenError):
            cb.call(fail)

    def test_reset(self):
        cb = CircuitBreaker("test", failure_threshold=1, recovery_timeout=60)

        def fail():
            raise ValueError("boom")

        with pytest.raises(ValueError):
            cb.call(fail)
        assert cb.state == CircuitState.OPEN

        cb.reset()
        assert cb.state == CircuitState.CLOSED
        assert cb.failures == 0

    def test_get_state(self):
        cb = CircuitBreaker("test", failure_threshold=2, recovery_timeout=30)
        state = cb.get_state()
        assert state["name"] == "test"
        assert state["state"] == "closed"
        assert state["failures"] == 0

        def fail():
            raise ValueError("fail")

        with pytest.raises(ValueError):
            cb.call(fail)

        state = cb.get_state()
        assert state["failures"] == 1
        assert state["last_error"] == "fail"

    def test_success_reduces_failure_count(self):
        cb = CircuitBreaker("test", failure_threshold=5, recovery_timeout=5)
        call_count = 0

        def flaky():
            nonlocal call_count
            call_count += 1
            if call_count <= 3:
                raise ValueError("transient")
            return "ok"

        for _ in range(3):
            with pytest.raises(ValueError):
                cb.call(flaky)

        assert cb.failures == 3

        cb.call(flaky)
        assert cb.failures == 2

    def test_concurrent_safety(self):
        import threading
        cb = CircuitBreaker("concurrent_test", failure_threshold=100, recovery_timeout=60)
        errors = []

        def call():
            try:
                cb.call(lambda: "ok")
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=call) for _ in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        assert cb.state == CircuitState.CLOSED


def test_get_circuit_registry():
    from app.middleware.circuit_breaker import get_circuit, get_all_circuit_states

    cb1 = get_circuit("registry_test_1", failure_threshold=3)
    cb2 = get_circuit("registry_test_1")
    assert cb1 is cb2

    states = get_all_circuit_states()
    assert "registry_test_1" in states
    assert states["registry_test_1"]["state"] == "closed"
