from __future__ import annotations

import argparse
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from closures import (
    all_of,
    in_range,
    length_between,
    make_counter,
    make_logger,
    matches,
    of_type,
    one_of,
    positive,
)
from decorators import ValidationError, cached, retries, timed, validate

NUMBER = of_type(int, float)
USERNAME = all_of(
    of_type(str),
    length_between(3, 20),
    matches(r"[a-z0-9_]+", "формату: малі латинські літери, цифри, _"),
)
EMAIL = matches(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", "формату e-mail")
CURRENCY = all_of(
    of_type(str), matches(r"[A-Z]{3}", "коду валюти ISO (3 великі літери)")
)


@dataclass(frozen=True)
class Services:

    bmi: Callable[[float, float], float]
    register_user: Callable[..., dict[str, Any]]
    apply_discount: Callable[[float, float], float]
    exchange_rate: Callable[[str], float]


def build_services(
    *,
    logger: Callable[[str], None],
    clock: Callable[[], float] = time.perf_counter,
    sleep: Callable[[float], None] = time.sleep,
    time_fn: Callable[[], float] = time.time,
    rate_provider: Callable[[str], float] | None = None,
    on_error: Callable[[ValidationError], None] | None = None,
) -> Services:

    @timed("bmi", unit="us", logger=logger, clock=clock)
    @validate(
        {
            "weight_kg": [NUMBER, in_range(1, 500)],
            "height_m": [NUMBER, in_range(0.3, 2.6)],
        },
        result=in_range(5, 150),
        logger=logger,
        on_error=on_error,
    )
    def bmi(weight_kg: float, height_m: float) -> float:
        """Індекс маси тіла, кг/м²."""
        return round(weight_kg / height_m**2, 1)

    @timed("register_user", logger=logger, clock=clock)
    @validate(
        {
            "username": USERNAME,
            "age": [of_type(int), in_range(14, 120)],
            "email": EMAIL,
            "role": one_of("user", "moderator", "admin"),
        },
        collect_all=True,
        logger=logger,
        on_error=on_error,
    )
    def register_user(
        username: str, age: int, email: str, role: str = "user"
    ) -> dict[str, Any]:
        """Зареєструвати користувача (усі помилки збираються разом)."""
        return {"username": username, "age": age, "email": email, "role": role}

    @timed("apply_discount", logger=logger, clock=clock)
    @validate(
        {"price": [NUMBER, positive()], "percent": [NUMBER, in_range(0, 100)]},
        result=in_range(0),
        logger=logger,
        on_error=on_error,
    )
    def apply_discount(price: float, percent: float) -> float:
        """Ціна зі знижкою у відсотках."""
        return round(price * (1 - percent / 100), 2)

    provider = rate_provider or {"USD": 41.5, "EUR": 48.2, "PLN": 11.3}.__getitem__

    @timed("exchange_rate", logger=logger, clock=clock)
    @validate(
        {"currency": CURRENCY}, result=positive(), logger=logger, on_error=on_error
    )
    @cached(ttl=60.0, time_fn=time_fn)
    @retries(
        attempts=3,
        exceptions=(ConnectionError, TimeoutError),
        delay=0.05,
        backoff=2.0,
        sleep=sleep,
        logger=logger,
    )
    def exchange_rate(currency: str) -> float:
        return provider(currency)

    return Services(bmi, register_user, apply_discount, exchange_rate)


def _flaky_provider(fail_times: int) -> Callable[[str], float]:
    calls = make_counter()
    rates = {"USD": 41.5, "EUR": 48.2}

    def provider(currency: str) -> float:
        if calls() <= fail_times:
            raise ConnectionError("API недоступне")
        return rates[currency]

    return provider


def _try(log: Callable[[str], None], title: str, call: Callable[[], object]) -> None:
    try:
        log(f"{title} -> {call()!r}")
    except ValidationError as e:
        log(f"{title} -> ValidationError")
        for err in e.errors:
            log(f"    • {err}")


def demo(
    log: Callable[[str], None], sleep: Callable[[float], None] = time.sleep
) -> int:
    rejected = 0

    def on_error(_: ValidationError) -> None:
        nonlocal rejected  # хук-замикання рахує відхилені виклики
        rejected += 1

    svc = build_services(
        logger=make_logger("LOG", log),
        sleep=sleep,
        rate_provider=_flaky_provider(fail_times=2),
        on_error=on_error,
    )

    log("=== Коректні дані ===")
    _try(log, "bmi(70, 1.75)", lambda: svc.bmi(70, 1.75))
    _try(
        log,
        "register_user('olena_k', 21, ...)",
        lambda: svc.register_user("olena_k", 21, "olena@example.com"),
    )
    _try(log, "apply_discount(1200, 15)", lambda: svc.apply_discount(1200, 15))
    _try(
        log, "exchange_rate('USD') (API падає 2 рази)", lambda: svc.exchange_rate("USD")
    )
    _try(
        log, "exchange_rate('USD') повторно (з кешу)", lambda: svc.exchange_rate("USD")
    )

    log("")
    log("=== Некоректні дані ===")
    _try(log, "bmi(-5, 1.75)", lambda: svc.bmi(-5, 1.75))
    _try(log, "bmi('70', 1.75)", lambda: svc.bmi("70", 1.75))  # type: ignore[arg-type]
    _try(log, "bmi(400, 0.5) (результат поза межами)", lambda: svc.bmi(400, 0.5))
    _try(
        log,
        "register_user('A!', 10, 'bad', role='root')",
        lambda: svc.register_user("A!", 10, "bad", role="root"),
    )
    _try(log, "apply_discount(100, 150)", lambda: svc.apply_discount(100, 150))
    _try(log, "exchange_rate('usd')", lambda: svc.exchange_rate("usd"))

    log("")
    log(f"Відхилено викликів (лічильник-замикання): {rejected}")
    log(
        f"Метадані збережено: bmi.__name__={svc.bmi.__name__!r}, "
        f"__doc__={svc.bmi.__doc__!r}"
    )
    return rejected


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="ЛР 6, варіант 9: декоратор валідації аргументів."
    )
    parser.add_argument("--weight", type=float, help="вага, кг (для розрахунку ІМТ)")
    parser.add_argument("--height", type=float, help="зріст, м (для розрахунку ІМТ)")
    args = parser.parse_args(argv)
    if (args.weight is None) != (args.height is None):
        parser.error("--weight і --height задаються разом")
    return args


def main(
    argv: Sequence[str] | None = None,
    *,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    args = parse_args(argv)
    if args.weight is None:
        demo(print, sleep)
        return 0

    svc = build_services(logger=make_logger("LOG"))
    try:
        print(f"ІМТ = {svc.bmi(args.weight, args.height)}")
    except ValidationError as e:
        print("Некоректні дані:")
        for err in e.errors:
            print(f"  • {err}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
