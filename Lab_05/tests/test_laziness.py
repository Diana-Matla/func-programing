"""Тести, які підтверджують лінивість: обчислено рівно стільки, скільки запитали."""

from datetime import date
from itertools import islice

from schedule import cyclic_schedule, plan_for_days, plan_until
from streams import drop, moving_average, naturals, sliding_window, take


def test_take_pulls_exactly_n(counting) -> None:  # type: ignore[no-untyped-def]
    src = counting(naturals())
    assert take(5, src) == [1, 2, 3, 4, 5]
    assert src.pulled == 5


def test_drop_is_lazy_until_consumed(counting) -> None:  # type: ignore[no-untyped-def]
    src = counting(naturals())
    rest = drop(3, src)
    assert src.pulled == 3  # промотано лише 3
    assert next(rest) == 4
    assert src.pulled == 4


def test_sliding_window_creation_is_lazy(counting) -> None:  # type: ignore[no-untyped-def]
    src = counting(naturals())
    windows = sliding_window(src, 3)
    assert src.pulled == 0  # ще нічого не обчислено
    assert take(2, windows) == [(1, 2, 3), (2, 3, 4)]
    assert src.pulled == 4  # k + (n - 1)


def test_moving_average_pipeline_is_lazy(counting) -> None:  # type: ignore[no-untyped-def]
    src = counting(naturals())
    avgs = moving_average(src, 2)
    assert src.pulled == 0
    assert list(islice(avgs, 3)) == [1.5, 2.5, 3.5]
    assert src.pulled == 4


def test_schedule_pulls_only_needed_shifts(counting) -> None:  # type: ignore[no-untyped-def]
    shifts = counting(["A", "B", "C"])
    schedule = cyclic_schedule(shifts, date(2026, 1, 1))
    assert shifts.pulled == 0  # створення розкладу нічого не обчислює
    take(2, schedule)
    assert shifts.pulled == 2  # cycle прочитав лише 2 зміни з 3


def test_plan_until_stops_on_infinite_schedule() -> None:
    # завершується, хоча розклад нескінченний
    plan = list(plan_until(cyclic_schedule(["X"], date(2026, 1, 1)), date(2026, 1, 3)))
    assert len(plan) == 3


def test_plan_for_huge_skip_does_not_build_list() -> None:
    # пропуск мільйона днів не створює мільйонного списку - лише прокрутка
    plan = plan_for_days(["A", "B"], 2, date(2026, 1, 1), skip=1_000_000)
    assert [p.day for p in plan] == [1_000_001, 1_000_002]
