"""Декоратори зберігають __name__, __doc__, __wrapped__ (functools.wraps)."""

import inspect
from collections.abc import Callable
from typing import Any

import pytest

from closures import positive
from decorators import cached, retries, timed, validate


def original(a: int, b: int = 2) -> int:
    """Original docstring."""
    return a + b


DECORATORS: list[Callable[[Callable[..., Any]], Callable[..., Any]]] = [
    validate({"a": positive()}),
    timed(logger=lambda _: None),
    retries(sleep=lambda _: None),
    cached(),
]


@pytest.mark.parametrize(
    "decorator", DECORATORS, ids=["validate", "timed", "retries", "cached"]
)
def test_metadata_preserved(
    decorator: Callable[[Callable[..., Any]], Callable[..., Any]],
) -> None:
    wrapped = decorator(original)
    assert wrapped.__name__ == "original"
    assert wrapped.__doc__ == "Original docstring."
    assert wrapped.__wrapped__ is original  # type: ignore[attr-defined]
    assert inspect.signature(wrapped) == inspect.signature(original)
    assert wrapped(1) == 3


def test_metadata_preserved_through_stack() -> None:
    stacked = timed(logger=lambda _: None)(
        validate({"a": positive()})(cached()(original))
    )
    assert stacked.__name__ == "original"
    assert stacked.__doc__ == "Original docstring."
    assert inspect.unwrap(stacked) is original
