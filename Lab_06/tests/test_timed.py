import pytest

from closures import make_log_collector
from decorators import timed


def fake_clock_from(ticks: list[float]):  # type: ignore[no-untyped-def]
    def clock() -> float:
        return ticks.pop(0)

    return clock


def test_timed_uses_clock_and_logger() -> None:
    logs: list[str] = []

    @timed(
        "work", unit="ms", logger=logs.append, clock=fake_clock_from([0.0, 0.012345])
    )
    def work(x: int) -> int:
        return x * x

    assert work(5) == 25
    assert logs == ["[timed] work took 12.345 ms"]


@pytest.mark.parametrize(
    ("unit", "expected"),
    [("s", "1.500 s"), ("ms", "1500.000 ms"), ("us", "1500000.000 us")],
)
def test_units(unit: str, expected: str) -> None:
    logs: list[str] = []

    @timed(unit=unit, logger=logs.append, clock=fake_clock_from([10.0, 11.5]))  # type: ignore[arg-type]
    def f() -> None:
        pass

    f()
    assert logs == [f"[timed] f took {expected}"]


def test_label_defaults_to_func_name() -> None:
    write, read = make_log_collector()

    @timed(logger=write, clock=fake_clock_from([0.0, 0.0]))
    def my_func() -> None:
        pass

    my_func()
    assert read() == ["[timed] my_func took 0.000 ms"]


def test_logs_even_on_exception() -> None:
    logs: list[str] = []

    @timed("boom", logger=logs.append, clock=fake_clock_from([1.0, 1.002]))
    def boom() -> None:
        raise RuntimeError("x")

    with pytest.raises(RuntimeError):
        boom()
    assert logs == ["[timed] boom took 2.000 ms"]


def test_invalid_unit() -> None:
    with pytest.raises(ValueError):
        timed(unit="h")  # type: ignore[arg-type]
