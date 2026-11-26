from itertools import starmap

import pytest

from streams import moving_average, naturals, sliding_window, take, window_sums


def test_windows_basic() -> None:
    assert list(sliding_window([1, 2, 3, 4], 3)) == [(1, 2, 3), (2, 3, 4)]


def test_window_sums_starmap() -> None:
    sums = list(starmap(lambda a, b: a + b, sliding_window(range(5), 2)))
    assert sums == [1, 3, 5, 7]


def test_window_sums_helper() -> None:
    assert list(window_sums(range(5), 2)) == [1, 3, 5, 7]


def test_k_equals_len() -> None:
    assert list(sliding_window([1, 2, 3], 3)) == [(1, 2, 3)]


def test_k_greater_than_len_is_empty() -> None:
    assert list(sliding_window([1, 2], 3)) == []


def test_empty_source() -> None:
    assert list(sliding_window([], 2)) == []


def test_k_one() -> None:
    assert list(sliding_window("abc", 1)) == [("a",), ("b",), ("c",)]


@pytest.mark.parametrize("k", [0, -1])
def test_invalid_k_raises_immediately(k: int) -> None:
    # помилка вже під час виклику, без next()
    with pytest.raises(ValueError):
        sliding_window([1, 2, 3], k)


def test_on_infinite_stream() -> None:
    assert take(10, window_sums(naturals(1), 3)) == [
        6,
        9,
        12,
        15,
        18,
        21,
        24,
        27,
        30,
        33,
    ]


def test_moving_average() -> None:
    assert list(moving_average([1, 2, 3, 4, 5], 2)) == [1.5, 2.5, 3.5, 4.5]
    assert list(moving_average([2, 4], 3)) == []
