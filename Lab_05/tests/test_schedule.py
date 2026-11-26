from datetime import date

import pytest

from schedule import (
    DayPlan,
    consecutive_days,
    cyclic_schedule,
    days_from,
    find_streak,
    format_plan,
    plan_for_days,
    plan_until,
    rotation,
    running_shift_count,
)
from streams import take

START = date(2026, 12, 1)  # вівторок
SHIFTS = ["Ранок", "День", "Ніч", "Вихідний"]


def test_days_from() -> None:
    assert take(3, days_from(date(2026, 12, 30))) == [
        date(2026, 12, 30),
        date(2026, 12, 31),
        date(2027, 1, 1),
    ]


def test_rotation_matches_cycle() -> None:
    assert take(7, rotation(["a", "b", "c"])) == ["a", "b", "c", "a", "b", "c", "a"]


def test_rotation_works_with_one_shot_iterator() -> None:
    assert take(5, rotation(iter(["x", "y"]))) == ["x", "y", "x", "y", "x"]


def test_rotation_empty() -> None:
    assert list(rotation([])) == []


def test_cyclic_schedule_numbering_and_cycle() -> None:
    plan = take(6, cyclic_schedule(SHIFTS, START))
    assert [p.day for p in plan] == [1, 2, 3, 4, 5, 6]
    assert [p.shift for p in plan] == [
        "Ранок",
        "День",
        "Ніч",
        "Вихідний",
        "Ранок",
        "День",
    ]
    assert plan[0] == DayPlan(1, START, "Ранок")
    assert plan[-1].date == date(2026, 12, 6)


def test_custom_first_day() -> None:
    assert take(1, cyclic_schedule(SHIFTS, START, first_day=0))[0].day == 0


def test_plan_for_days() -> None:
    plan = plan_for_days(SHIFTS, 10, START)
    assert len(plan) == 10
    assert plan[9] == DayPlan(10, date(2026, 12, 10), "День")


def test_plan_for_days_with_skip_keeps_numbering() -> None:
    plan = plan_for_days(SHIFTS, 3, START, skip=4)
    assert plan == [
        DayPlan(5, date(2026, 12, 5), "Ранок"),
        DayPlan(6, date(2026, 12, 6), "День"),
        DayPlan(7, date(2026, 12, 7), "Ніч"),
    ]


def test_zero_days() -> None:
    assert plan_for_days(SHIFTS, 0, START) == []


def test_empty_shifts_give_empty_schedule() -> None:
    assert list(cyclic_schedule([], START)) == []
    assert plan_for_days([], 5, START) == []


def test_negative_days_raise() -> None:
    with pytest.raises(ValueError):
        plan_for_days(SHIFTS, -1, START)


def test_plan_until() -> None:
    plan = list(plan_until(cyclic_schedule(SHIFTS, START), date(2026, 12, 3)))
    assert [p.shift for p in plan] == ["Ранок", "День", "Ніч"]


def test_plan_until_before_start_is_empty() -> None:
    assert list(plan_until(cyclic_schedule(SHIFTS, START), date(2026, 11, 30))) == []


def test_running_shift_count() -> None:
    counts = take(9, running_shift_count(cyclic_schedule(SHIFTS, START), "Ніч"))
    assert counts == [0, 0, 1, 1, 1, 1, 2, 2, 2]


def test_consecutive_days() -> None:
    windows = take(2, consecutive_days(cyclic_schedule(SHIFTS, START), 3))
    assert [[p.shift for p in w] for w in windows] == [
        ["Ранок", "День", "Ніч"],
        ["День", "Ніч", "Вихідний"],
    ]


def test_consecutive_days_k_greater_than_finite_plan() -> None:
    assert list(consecutive_days(plan_for_days(SHIFTS, 2, START), 3)) == []


def test_consecutive_days_invalid_k() -> None:
    with pytest.raises(ValueError):
        consecutive_days(cyclic_schedule(SHIFTS, START), 0)


def test_find_streak_found() -> None:
    shifts = ["Ранок", "Ніч", "Ніч", "Вихідний"]
    streak = find_streak(cyclic_schedule(shifts, START), "Ніч", 2, horizon=10)
    assert streak is not None
    assert [p.day for p in streak] == [2, 3]


def test_find_streak_not_found_terminates() -> None:
    # у нескінченному розкладі серії немає, але horizon гарантує завершення
    assert find_streak(cyclic_schedule(SHIFTS, START), "Ніч", 2, horizon=100) is None


def test_find_streak_negative_horizon() -> None:
    with pytest.raises(ValueError):
        find_streak(cyclic_schedule(SHIFTS, START), "Ніч", 2, horizon=-1)


def test_format_plan() -> None:
    lines = list(format_plan(plan_for_days(SHIFTS, 1, START)))
    assert lines == ["День   1 | 01.12.2026 (Вт) | Ранок"]
