from __future__ import annotations

import argparse
from collections.abc import Sequence
from datetime import date
from itertools import islice

from schedule import (
    cyclic_schedule,
    find_streak,
    format_plan,
    plan_for_days,
    plan_until,
    running_shift_count,
)
from streams import (
    drop,
    fib_stream,
    moving_average,
    naturals,
    prefix_products,
    prefix_sums,
    take,
    window_sums,
)

DEFAULT_SHIFTS = "Ранок,День,Ніч,Ніч,Вихідний"


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="ЛР 5, варіант 9: нескінченний циклічний розклад змін."
    )
    parser.add_argument(
        "--shifts",
        default=DEFAULT_SHIFTS,
        help=f"зміни через кому (за замовчуванням: {DEFAULT_SHIFTS!r})",
    )
    parser.add_argument("--days", type=int, default=10, help="на скільки днів план")
    parser.add_argument(
        "--start",
        type=date.fromisoformat,
        default=date.today(),
        help="дата першого дня у форматі РРРР-ММ-ДД (за замовчуванням сьогодні)",
    )
    parser.add_argument("--skip", type=int, default=0, help="пропустити перші N днів")
    parser.add_argument(
        "--until",
        type=date.fromisoformat,
        default=None,
        help="показати розклад до цієї дати включно (РРРР-ММ-ДД)",
    )
    parser.add_argument(
        "--window", type=int, default=2, help="довжина серії однакових змін для пошуку"
    )
    args = parser.parse_args(argv)
    if args.days < 0 or args.skip < 0:
        parser.error("--days і --skip мають бути >= 0")
    if args.window <= 0:
        parser.error("--window має бути > 0")
    return args


def general_demo() -> None:
    print("=== Загальне демо (методичка) ===")
    print("Перші 10 Фібоначчі:        ", take(10, fib_stream()))
    print("Фібоначчі drop 5, take 8:  ", take(8, drop(5, fib_stream())))
    print("Суми по вікну 3 (1,2,3..): ", take(10, window_sums(naturals(1), 3)))
    print("Рухоме середнє k=2:        ", take(5, moving_average(naturals(1), 2)))
    print("Префіксні суми [1..4]:     ", list(prefix_sums([1, 2, 3, 4])))
    print("Префіксні добутки [1..4]:  ", list(prefix_products([1, 2, 3, 4])))
    print()


def schedule_demo(args: argparse.Namespace) -> None:
    shifts = [s.strip() for s in args.shifts.split(",") if s.strip()]
    print("=== Варіант 9: циклічний розклад ===")
    print(f"Цикл змін: {shifts}")
    if not shifts:
        print("Список змін порожній - розклад порожній.")
        return

    print(f"\nПлан на {args.days} дн. (пропущено перших {args.skip}):")
    plan = plan_for_days(shifts, args.days, args.start, skip=args.skip)
    for line in format_plan(plan):
        print("  " + line)

    if args.until is not None:
        print(f"\nРозклад до {args.until:%d.%m.%Y} включно (takewhile):")
        for line in format_plan(
            plan_until(cyclic_schedule(shifts, args.start), args.until)
        ):
            print("  " + line)

    last = shifts[-1]
    counts = take(
        args.days, running_shift_count(cyclic_schedule(shifts, args.start), last)
    )
    print(f"\nНакопичена кількість змін '{last}' (accumulate): {counts}")

    horizon = max(args.days, len(shifts) + args.window)
    print(
        f"\nПошук {args.window} днів поспіль з однаковою зміною "
        f"(горизонт {horizon} дн.):"
    )
    found = False
    for shift in dict.fromkeys(shifts):  # унікальні зміни у порядку появи
        streak = find_streak(
            cyclic_schedule(shifts, args.start), shift, args.window, horizon
        )
        if streak is not None:
            found = True
            print(
                f"  '{shift}': дні {streak[0].day}-{streak[-1].day} "
                f"({streak[0].date:%d.%m}-{streak[-1].date:%d.%m})"
            )
    if not found:
        print("  не знайдено")

    print("\nПерші 3 рядки нескінченного розкладу (islice):")
    for line in format_plan(islice(cyclic_schedule(shifts, args.start), 3)):
        print("  " + line)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    general_demo()
    schedule_demo(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
