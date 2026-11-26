from itertools import islice

from streams import drop, fib_stream, take


def test_first_10() -> None:
    assert list(islice(fib_stream(), 10)) == [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]


def test_take_zero() -> None:
    assert take(0, fib_stream()) == []


def test_drop_5_take_8() -> None:
    assert take(8, drop(5, fib_stream())) == [5, 8, 13, 21, 34, 55, 89, 144]


def test_fib_property() -> None:
    xs = take(30, fib_stream())
    assert all(xs[i] == xs[i - 1] + xs[i - 2] for i in range(2, len(xs)))


def test_each_call_is_new_stream() -> None:
    assert take(3, fib_stream()) == take(3, fib_stream()) == [0, 1, 1]
