"""Спільні фікстури та помічники для тестів."""

from __future__ import annotations

import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import TypeVar

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

T = TypeVar("T")


class CountingIterator(Iterator[T]):
    """Ітератор-обгортка, що рахує, скільки елементів з нього реально взяли."""

    def __init__(self, source: Iterable[T]) -> None:
        self._it = iter(source)
        self.pulled = 0

    def __iter__(self) -> CountingIterator[T]:
        return self

    def __next__(self) -> T:
        value = next(self._it)
        self.pulled += 1
        return value


@pytest.fixture
def counting() -> type[CountingIterator[object]]:
    return CountingIterator
