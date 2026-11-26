from itertools import count, islice

import pytest

from streams import drop, naturals, take


def test_take_drop_on_count() -> None:
    xs = count(1)
    assert take(5, xs) == [1, 2, 3, 4, 5]
    # важливо: xs вже просунутий до 6
    assert take(3, xs) == [6, 7, 8]


def test_drop_then_take() -> None:
    xs = drop(10, count(0))
    assert list(islice(xs, 3)) == [10, 11, 12]


def test_take_more_than_available() -> None:
    assert take(10, [1, 2, 3]) == [1, 2, 3]


def test_drop_more_than_available() -> None:
    assert list(drop(10, [1, 2, 3])) == []


def test_empty_source() -> None:
    assert take(5, []) == []
    assert list(drop(5, [])) == []


def test_zero() -> None:
    assert take(0, count()) == []
    assert take(3, drop(0, naturals())) == [1, 2, 3]


@pytest.mark.parametrize("func", [take, drop])
def test_negative_n_raises(func: object) -> None:
    with pytest.raises(ValueError):
        func(-1, [1, 2, 3])  # type: ignore[operator]
