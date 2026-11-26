"""Параметризовані декоратори (фабрики декораторів) для ЛР 6, варіант 9.

- ``validate`` - перевірка аргументів (і, за бажанням, результату) до/після виклику;
- ``timed``    - лог часу виконання (ін'єкція clock/logger);
- ``retries``  - повтори з експоненційним бекофом (ін'єкція sleep/logger/rand);
- ``cached``   - кеш з TTL та інвалідацією (ін'єкція time_fn).

Структура кожного: factory(...) -> decorator(func) -> wrapper(*args, **kwargs).
Параметри фабрики доходять до wrapper через замикання.
"""

from __future__ import annotations

import functools
import inspect
import random
import threading
import time
from collections.abc import Callable, Hashable, Mapping, Sequence
from typing import Any, Literal, NamedTuple, ParamSpec, Protocol, TypeVar, cast

from closures import Validator

P = ParamSpec("P")
R = TypeVar("R")
P_co = ParamSpec("P_co")
R_co = TypeVar("R_co", covariant=True)


def _noop(_: str) -> None:
    """Логер за замовчуванням: нічого не робить."""


# ==========================================================================
# validate
# ==========================================================================
class FieldError(NamedTuple):
    """Одна помилка валідації: параметр, значення, повідомлення."""

    param: str
    value: Any
    message: str

    def __str__(self) -> str:
        return f"{self.param}={self.value!r}: {self.message}"


class ValidationError(ValueError):
    """Власний виняток: аргументи (або результат) не пройшли перевірку."""

    def __init__(self, func_name: str, errors: Sequence[FieldError]) -> None:
        self.func_name = func_name
        self.errors: tuple[FieldError, ...] = tuple(errors)
        details = "; ".join(str(e) for e in self.errors)
        super().__init__(f"{func_name}: {details}")


RESULT_KEY = "return"


def validate(
    rules: Mapping[str, Validator | Sequence[Validator]] | None = None,
    *,
    result: Validator | None = None,
    collect_all: bool = False,
    logger: Callable[[str], None] = _noop,
    on_error: Callable[[ValidationError], None] | None = None,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Фабрика декоратора валідації.

    Args:
        rules: ``{ім'я_параметра: валідатор або список валідаторів}``.
            Валідатор - будь-який ``Callable[[Any], str | None]``.
        result: валідатор результату (пост-умова), перевіряється після виклику.
        collect_all: ``False`` - зупинитися на першій помилці;
            ``True`` - зібрати помилки з усіх параметрів.
        logger: куди писати повідомлення про відхилені виклики.
        on_error: хук, що отримує ``ValidationError`` перед її киданням
            (наприклад, лічильник помилок-замикання).

    Raises:
        ValueError: одразу під час декорування, якщо в ``rules`` є ім'я,
            якого немає в сигнатурі функції.
        ValidationError: під час виклику, якщо дані некоректні. Сама функція
            в цьому разі НЕ викликається.
    """
    normalized: dict[str, tuple[Validator, ...]] = {
        name: (v,) if callable(v) else tuple(v) for name, v in (rules or {}).items()
    }

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        sig = inspect.signature(func)  # слідує за __wrapped__ вкладених декораторів
        unknown = sorted(set(normalized) - set(sig.parameters))
        if unknown:
            raise ValueError(
                f"validate: {func.__qualname__} не має параметрів {unknown}"
            )
        name = func.__name__

        def fail(errors: list[FieldError]) -> None:
            error = ValidationError(name, errors)
            logger(f"[validate] rejected {error}")
            if on_error is not None:
                on_error(error)
            raise error

        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            bound = sig.bind(*args, **kwargs)  # TypeError при зайвих/відсутніх аргум.
            bound.apply_defaults()  # перевіряємо й значення за замовчуванням

            errors: list[FieldError] = []
            for param, validators in normalized.items():
                value = bound.arguments[param]
                for validator in validators:
                    message = validator(value)
                    if message is not None:
                        errors.append(FieldError(param, value, message))
                        break  # для одного параметра достатньо першої помилки
                if errors and not collect_all:
                    break
            if errors:
                fail(errors)

            value = func(*args, **kwargs)

            if result is not None:
                message = result(value)
                if message is not None:
                    fail([FieldError(RESULT_KEY, value, message)])
            return value

        return wrapper

    return decorator


# ==========================================================================
# timed
# ==========================================================================
_UNITS: dict[str, float] = {"s": 1.0, "ms": 1e3, "us": 1e6}


def timed(
    label: str | None = None,
    *,
    unit: Literal["s", "ms", "us"] = "ms",
    logger: Callable[[str], None] = print,
    clock: Callable[[], float] = time.perf_counter,  # ін'єкція для тестів
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Логує час виконання функції (навіть якщо вона кинула виняток)."""
    if unit not in _UNITS:
        raise ValueError(
            f"timed: unit має бути одним із {tuple(_UNITS)}, а не {unit!r}"
        )
    factor = _UNITS[unit]

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        name = label or func.__name__

        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            t0 = clock()
            try:
                return func(*args, **kwargs)
            finally:
                dt = (clock() - t0) * factor
                logger(f"[timed] {name} took {dt:.3f} {unit}")

        return wrapper

    return decorator


# ==========================================================================
# retries
# ==========================================================================
def retries(
    attempts: int = 3,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
    delay: float = 0.0,
    backoff: float = 1.0,  # 1.0 -> фіксована затримка; > 1.0 -> експоненційна
    jitter: float = 0.0,  # максимальний додатковий випадковий шум, сек
    *,
    sleep: Callable[[float], None] = time.sleep,  # ін'єкція для тестів
    logger: Callable[[str], None] = _noop,
    rand: Callable[[], float] = random.random,  # ін'єкція для детермінованого jitter
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Повторює виклик при винятках із ``exceptions``.

    Затримка перед спробою i+1: ``delay * backoff**(i-1) + rand() * jitter``.
    Інші винятки (зокрема ValidationError, якщо її не вказано) не повторюються.
    """
    if attempts < 1:
        raise ValueError(f"retries: attempts має бути >= 1, отримано {attempts}")
    if delay < 0 or jitter < 0:
        raise ValueError("retries: delay і jitter мають бути >= 0")
    if backoff < 1.0:
        raise ValueError(f"retries: backoff має бути >= 1.0, отримано {backoff}")

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            for i in range(1, attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    if i == attempts:
                        logger(f"[retries] fail after {i} attempts: {e!r}")
                        raise
                    wait = delay * backoff ** (i - 1) + (
                        rand() * jitter if jitter else 0.0
                    )
                    logger(f"[retries] attempt {i} failed: {e!r}; sleeping {wait:.3f}s")
                    sleep(wait)
            raise AssertionError("unreachable")  # pragma: no cover

        return wrapper

    return decorator


# ==========================================================================
# cached
# ==========================================================================
class CachedFunction(Protocol[P_co, R_co]):
    """Тип обгортки ``cached``: функція + методи керування кешем."""

    def __call__(self, *args: P_co.args, **kwargs: P_co.kwargs) -> R_co: ...

    def cache_clear(self) -> None: ...

    def cache_invalidate(
        self, predicate: Callable[[tuple[Any, ...], dict[str, Any]], bool]
    ) -> int: ...

    def cache_size(self) -> int: ...


def make_key(args: tuple[Any, ...], kwargs: dict[str, Any]) -> Hashable:
    """Простий ключ для хешованих аргументів."""
    return (args, tuple(sorted(kwargs.items())))


def cached(
    *,
    ttl: float | None = None,  # сек; None = безстроково
    time_fn: Callable[[], float] = time.time,  # ін'єкція для тестів
) -> Callable[[Callable[P, R]], CachedFunction[P, R]]:
    """Кеш результатів з TTL і методами ``cache_clear`` / ``cache_invalidate``."""
    if ttl is not None and ttl <= 0:
        raise ValueError(f"cached: ttl має бути > 0 або None, отримано {ttl}")

    def decorator(func: Callable[P, R]) -> CachedFunction[P, R]:
        cache: dict[Hashable, tuple[float | None, R]] = {}
        lock = threading.Lock()

        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            key = make_key(args, kwargs)
            now = time_fn()
            with lock:
                if key in cache:
                    exp, val = cache[key]
                    if exp is None or now < exp:
                        return val
                    del cache[key]  # протухло
            # обчислюємо поза локом, щоб не тримати блокування довго
            val = func(*args, **kwargs)
            with lock:
                cache[key] = (None if ttl is None else now + ttl, val)
            return val

        def cache_clear() -> None:
            with lock:
                cache.clear()

        def cache_invalidate(
            predicate: Callable[[tuple[Any, ...], dict[str, Any]], bool],
        ) -> int:
            removed = 0
            with lock:
                for k in list(cache):
                    args_k, kwargs_k = cast(
                        tuple[tuple[Any, ...], tuple[tuple[str, Any], ...]], k
                    )
                    if predicate(args_k, dict(kwargs_k)):
                        del cache[k]
                        removed += 1
            return removed

        def cache_size() -> int:
            with lock:
                return len(cache)

        wrapped = cast(CachedFunction[P, R], wrapper)
        wrapped.cache_clear = cache_clear  # type: ignore[method-assign]
        wrapped.cache_invalidate = cache_invalidate  # type: ignore[method-assign]
        wrapped.cache_size = cache_size  # type: ignore[method-assign]
        return wrapped

    return decorator
