"""Замикання (closures) для ЛР 6, варіант 9.

1. Базові патерни з методички: ``make_counter`` (стан через ``nonlocal``)
   та ``make_logger`` (ін'єкція залежності - префікс і "приймач" рядків).
2. Фабрика валідаторів-замикань. Кожна фабрика (``in_range``, ``matches``, ...)
   захоплює свої параметри і повертає валідатор ``Callable[[Any], str | None]``:
   ``None`` - значення коректне, рядок - текст помилки.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any, TypeAlias

Validator: TypeAlias = Callable[[Any], str | None]

__all__ = [
    "Validator",
    "make_counter",
    "make_logger",
    "make_log_collector",
    "in_range",
    "of_type",
    "positive",
    "non_empty",
    "length_between",
    "matches",
    "one_of",
    "predicate",
    "all_of",
    "optional",
]


# --------------------------------------------------------------------------
# Базові замикання
# --------------------------------------------------------------------------
def make_counter(start: int = 0) -> Callable[[], int]:
    """Лічильник викликів: стан ``value`` у замиканні, змінюється через nonlocal."""
    value = start

    def inc() -> int:
        nonlocal value  # зміна змінної із зовнішньої області
        value += 1
        return value

    return inc


def make_logger(
    prefix: str, sink: Callable[[str], None] = print
) -> Callable[[str], None]:
    """Логер з префіксом. ``sink`` - куди писати (print, файл, список у тестах)."""

    def log(msg: str) -> None:
        sink(f"[{prefix}] {msg}")

    return log


def make_log_collector() -> tuple[Callable[[str], None], Callable[[], list[str]]]:
    """Пара замикань над одним спільним списком: (записати, отримати копію історії).

    Зручна фейкова залежність ``logger`` для тестів.
    """
    history: list[str] = []

    def write(msg: str) -> None:
        history.append(msg)

    def read() -> list[str]:
        return list(history)

    return write, read


# --------------------------------------------------------------------------
# Фабрика валідаторів-замикань
# --------------------------------------------------------------------------
def in_range(
    min_value: float | None = None,
    max_value: float | None = None,
    *,
    inclusive: bool = True,
) -> Validator:
    """Значення в діапазоні [min, max] (або (min, max) при ``inclusive=False``)."""
    if min_value is None and max_value is None:
        raise ValueError("in_range: потрібна хоча б одна межа")
    if min_value is not None and max_value is not None and min_value > max_value:
        raise ValueError(f"in_range: min ({min_value}) > max ({max_value})")

    lo_sign, hi_sign = (">=", "<=") if inclusive else (">", "<")

    def check(value: Any) -> str | None:
        try:
            if min_value is not None and (
                value < min_value if inclusive else value <= min_value
            ):
                return f"має бути {lo_sign} {min_value}, отримано {value!r}"
            if max_value is not None and (
                value > max_value if inclusive else value >= max_value
            ):
                return f"має бути {hi_sign} {max_value}, отримано {value!r}"
        except TypeError:
            return f"не можна порівняти {type(value).__name__} з числом"
        return None

    return check


def of_type(*types: type, allow_bool: bool = False) -> Validator:
    """Значення має один із типів ``types``.

    ``bool`` у Python - підклас ``int``, тому за замовчуванням True/False
    відхиляються, якщо явно не дозволені (``allow_bool=True``) або bool не в ``types``.
    """
    if not types:
        raise ValueError("of_type: потрібен хоча б один тип")
    names = " | ".join(t.__name__ for t in types)
    reject_bool = not allow_bool and bool not in types

    def check(value: Any) -> str | None:
        if (reject_bool and isinstance(value, bool)) or not isinstance(value, types):
            return f"очікується {names}, отримано {type(value).__name__}"
        return None

    return check


def positive() -> Validator:
    """Строго додатне число."""
    return in_range(0, None, inclusive=False)


def non_empty() -> Validator:
    """Непорожній рядок/колекція (рядок з одних пробілів теж вважається порожнім)."""

    def check(value: Any) -> str | None:
        if isinstance(value, str):
            return None if value.strip() else "не може бути порожнім"
        try:
            return None if len(value) > 0 else "не може бути порожнім"
        except TypeError:
            return f"{type(value).__name__} не має довжини"

    return check


def length_between(min_len: int = 0, max_len: int | None = None) -> Validator:
    """Довжина в межах [min_len, max_len]."""
    if min_len < 0 or (max_len is not None and max_len < min_len):
        raise ValueError(f"length_between: некоректні межі {min_len}..{max_len}")

    def check(value: Any) -> str | None:
        try:
            n = len(value)
        except TypeError:
            return f"{type(value).__name__} не має довжини"
        if n < min_len:
            return f"довжина має бути >= {min_len}, отримано {n}"
        if max_len is not None and n > max_len:
            return f"довжина має бути <= {max_len}, отримано {n}"
        return None

    return check


def matches(pattern: str, description: str | None = None) -> Validator:
    """Рядок повністю відповідає регулярному виразу (компілюється один раз)."""
    regex = re.compile(pattern)  # захоплюється замиканням
    what = description or f"шаблону {pattern!r}"

    def check(value: Any) -> str | None:
        if not isinstance(value, str):
            return f"очікується str, отримано {type(value).__name__}"
        return None if regex.fullmatch(value) else f"не відповідає {what}"

    return check


def one_of(*choices: Any) -> Validator:
    """Значення - один із дозволених варіантів."""
    if not choices:
        raise ValueError("one_of: потрібен хоча б один варіант")
    allowed = tuple(choices)

    def check(value: Any) -> str | None:
        return None if value in allowed else f"має бути одним із {allowed}"

    return check


def predicate(test: Callable[[Any], bool], message: str) -> Validator:
    """Довільна умова: ``test(value)`` має повернути True."""

    def check(value: Any) -> str | None:
        return None if test(value) else message

    return check


def all_of(*validators: Validator) -> Validator:
    """Композиція: усі валідатори по черзі, повертається перша помилка."""

    def check(value: Any) -> str | None:
        for validator in validators:
            error = validator(value)
            if error is not None:
                return error
        return None

    return check


def optional(validator: Validator) -> Validator:
    """Пропускає ``None``, інакше застосовує ``validator``."""

    def check(value: Any) -> str | None:
        return None if value is None else validator(value)

    return check
