import operator
from itertools import accumulate

from streams import (
    drop_while,
    fib_stream,
    naturals,
    pairwise_apply,
    prefix_products,
    prefix_sums,
    take,
    take_while,
)


def test_accumulate_sum_prod() -> None:
    assert list(accumulate([1, 2, 3, 4])) == [1, 3, 6, 10]
    assert list(accumulate([1, 2, 3, 4], operator.mul)) == [1, 2, 6, 24]


def test_accumulate_max() -> None:
    assert list(accumulate([3, 1, 4, 1, 5], max)) == [3, 3, 4, 4, 5]


def test_wrappers() -> None:
    assert list(prefix_sums([1, 2, 3, 4])) == [1, 3, 6, 10]
    assert list(prefix_products([1, 2, 3, 4])) == [1, 2, 6, 24]
    assert list(prefix_sums([])) == []


def test_prefix_sums_on_infinite_stream() -> None:
    # трикутні числа з нескінченного потоку
    assert take(5, prefix_sums(naturals(1))) == [1, 3, 6, 10, 15]


def test_take_while_drop_while() -> None:
    assert list(take_while(lambda x: x < 20, fib_stream())) == [0, 1, 1, 2, 3, 5, 8, 13]
    assert take(3, drop_while(lambda x: x <= 0, [-2, 0, 3, -1, 4])) == [3, -1, 4]


def test_pairwise_apply() -> None:
    assert list(pairwise_apply(operator.sub, [10, 7, 3])) == [3, 4]
