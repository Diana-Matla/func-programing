from __future__ import annotations

from collections.abc import Iterable, Iterator
from datetime import date, timedelta
from itertools import accumulate, count, cycle, islice, starmap, takewhile
from typing import NamedTuple

from streams import drop, sliding_window, take

WEEKDAYS_UA: tuple[str, ...] = ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд")


class DayPlan(NamedTuple):

    day: int
    date: date
    shift: str

    def __str__(self) -> str:
        weekday = WEEKDAYS_UA[self.date.weekday()]
        return f"День {self.day:>3} | {self.date:%d.%m.%Y} ({weekday}) | {self.shift}"


def days_from(start: date) -> Iterator[date]:
    current = start
    while True:
        yield current
        current += timedelta(days=1)


def rotation(shifts: Iterable[str]) -> Iterator[str]:
    saved: list[str] = []
    for shift in shifts:
        saved.append(shift)
        yield shift
    if not saved:
        return
    while True:
        yield from saved


def cyclic_schedule(
    shifts: Iterable[str], start: date, first_day: int = 1
) -> Iterator[DayPlan]:
    return starmap(DayPlan, zip(count(first_day), days_from(start), cycle(shifts)))


def plan_for_days(
    shifts: Iterable[str], n_days: int, start: date, skip: int = 0
) -> list[DayPlan]:
    return take(n_days, drop(skip, cyclic_schedule(shifts, start)))


def plan_until(schedule: Iterable[DayPlan], end: date) -> Iterator[DayPlan]:
    return takewhile(lambda p: p.date <= end, schedule)


def running_shift_count(schedule: Iterable[DayPlan], shift: str) -> Iterator[int]:
    return accumulate(int(p.shift == shift) for p in schedule)


def consecutive_days(
    schedule: Iterable[DayPlan], k: int
) -> Iterator[tuple[DayPlan, ...]]:
    return sliding_window(schedule, k)


def find_streak(
    schedule: Iterable[DayPlan], shift: str, k: int, horizon: int
) -> tuple[DayPlan, ...] | None:
    if horizon < 0:
        raise ValueError(f"horizon must be >= 0, got {horizon}")
    windows = consecutive_days(islice(schedule, horizon), k)
    return next((w for w in windows if all(p.shift == shift for p in w)), None)


def format_plan(plan: Iterable[DayPlan]) -> Iterator[str]:
    return (str(p) for p in plan)
