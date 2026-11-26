from __future__ import annotations

import operator
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from itertools import accumulate, count, dropwhile, islice, starmap, takewhile
from typing import TypeVar

T = TypeVar("T")

__all__ = [
    "fib_stream",
    "naturals",
    "take",
    "drop",
    "sliding_window",
    "moving_average",
    "window_sums",
    "prefix_sums",
    "prefix_products",
    "take_while",
    "drop_while",
    "pairwise_apply",
]


def fib_stream() -> Iterator[int]:
    a, b = 0, 1
    while True:
        yield a
        a, b = b, a + b


def naturals(start: int = 1) -> Iterator[int]:
    yield from count(start)


def take(n: int, it: Iterable[T]) -> list[T]:
    if n < 0:
        raise ValueError(f"n must be >= 0, got {n}")
    return list(islice(it, n))


def drop(n: int, it: Iterable[T]) -> Iterator[T]:
    if n < 0:
        raise ValueError(f"n must be >= 0, got {n}")
    iterator = iter(it)
    next(islice(iterator, n, n), None)  # "промотуємо" n елементів
    return iterator


def sliding_window(it: Iterable[T], k: int) -> Iterator[tuple[T, ...]]:
    if k <= 0:
        raise ValueError(f"window size k must be > 0, got {k}")
    return _sliding_window(iter(it), k)


def _sliding_window(it: Iterator[T], k: int) -> Iterator[tuple[T, ...]]:
    dq: deque[T] = deque(islice(it, k), maxlen=k)
    if len(dq) < k:
        return
    yield tuple(dq)
    for x in it:
        dq.append(x)
        yield tuple(dq)


def window_sums(it: Iterable[float], k: int) -> Iterator[float]:
    return map(sum, sliding_window(it, k))


def moving_average(it: Iterable[float], k: int) -> Iterator[float]:
    return (s / k for s in window_sums(it, k))


def prefix_sums(it: Iterable[int]) -> Iterator[int]:
    return accumulate(it)


def prefix_products(it: Iterable[int]) -> Iterator[int]:
    return accumulate(it, operator.mul)


def take_while(pred: Callable[[T], bool], it: Iterable[T]) -> Iterator[T]:
    return takewhile(pred, it)


def drop_while(pred: Callable[[T], bool], it: Iterable[T]) -> Iterator[T]:
    return dropwhile(pred, it)


def pairwise_apply(func: Callable[[T, T], T], it: Iterable[T]) -> Iterator[T]:
    return starmap(func, sliding_window(it, 2))
