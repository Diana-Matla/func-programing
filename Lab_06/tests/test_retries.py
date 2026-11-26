import pytest

from decorators import retries


def test_retries_no_sleep() -> None:
    calls = {"n": 0}
    sleeps: list[float] = []

    @retries(attempts=3, delay=0, sleep=sleeps.append)
    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise RuntimeError("boom")
        return "ok"

    assert flaky() == "ok"
    assert calls["n"] == 3
    assert sleeps == [0.0, 0.0]


def test_exponential_backoff_with_deterministic_jitter() -> None:
    sleeps: list[float] = []
    logs: list[str] = []

    @retries(
        attempts=4,
        delay=0.1,
        backoff=2.0,
        jitter=0.5,
        sleep=sleeps.append,
        logger=logs.append,
        rand=lambda: 0.5,
    )
    def always_fails() -> None:
        raise ConnectionError("down")

    with pytest.raises(ConnectionError):
        always_fails()
    assert sleeps == pytest.approx([0.35, 0.45, 0.65])  # 0.1*2**i + 0.25
    assert len(logs) == 4
    assert logs[-1] == "[retries] fail after 4 attempts: ConnectionError('down')"


def test_fixed_delay() -> None:
    sleeps: list[float] = []

    @retries(attempts=3, delay=1.0, sleep=sleeps.append)
    def f() -> None:
        raise TimeoutError

    with pytest.raises(TimeoutError):
        f()
    assert sleeps == [1.0, 1.0]


def test_not_listed_exception_is_not_retried() -> None:
    calls = {"n": 0}

    @retries(attempts=5, exceptions=(ConnectionError,), sleep=lambda _: None)
    def f() -> None:
        calls["n"] += 1
        raise ValueError("bad input")

    with pytest.raises(ValueError):
        f()
    assert calls["n"] == 1


def test_single_attempt_no_sleep() -> None:
    sleeps: list[float] = []

    @retries(attempts=1, sleep=sleeps.append)
    def f() -> None:
        raise RuntimeError

    with pytest.raises(RuntimeError):
        f()
    assert sleeps == []


@pytest.mark.parametrize(
    "kwargs", [{"attempts": 0}, {"delay": -1}, {"jitter": -0.1}, {"backoff": 0.5}]
)
def test_invalid_params(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        retries(**kwargs)  # type: ignore[arg-type]
