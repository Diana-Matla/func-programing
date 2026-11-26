import pytest

from decorators import cached


def test_cached_ttl_and_invalidate() -> None:
    t = 1000.0

    def time_fn() -> float:
        return t

    hit = {"n": 0}

    @cached(ttl=1.0, time_fn=time_fn)
    def f(x: int) -> int:
        hit["n"] += 1
        return x * 2

    assert f(10) == 20  # обчислив
    assert f(10) == 20  # з кешу
    assert hit["n"] == 1

    t += 2.0  # TTL минув
    assert f(10) == 20
    assert hit["n"] == 2

    removed = f.cache_invalidate(lambda a, kw: a == (10,))
    assert removed == 1
    assert f(10) == 20
    assert hit["n"] == 3


def test_ttl_boundary() -> None:
    t = [0.0]
    calls = {"n": 0}

    @cached(ttl=5.0, time_fn=lambda: t[0])
    def f() -> int:
        calls["n"] += 1
        return 1

    f()
    t[0] = 4.999
    f()
    assert calls["n"] == 1
    t[0] = 5.0  # рівно на межі - вже протухло
    f()
    assert calls["n"] == 2


def test_no_ttl_never_expires() -> None:
    t = [0.0]
    calls = {"n": 0}

    @cached(time_fn=lambda: t[0])
    def f() -> int:
        calls["n"] += 1
        return 1

    f()
    t[0] = 1e12
    f()
    assert calls["n"] == 1


def test_cache_clear_and_size() -> None:
    @cached()
    def sq(x: int) -> int:
        return x * x

    for i in range(3):
        sq(i)
    assert sq.cache_size() == 3
    sq.cache_clear()
    assert sq.cache_size() == 0


def test_invalidate_by_kwargs_predicate() -> None:
    @cached()
    def price(product_id: int, *, currency: str = "UAH") -> str:
        return f"{product_id}-{currency}"

    price(1, currency="USD")
    price(1, currency="UAH")
    price(2, currency="USD")
    assert price.cache_invalidate(lambda a, kw: kw.get("currency") == "USD") == 2
    assert price.cache_size() == 1


def test_args_and_kwargs_are_different_keys() -> None:
    calls = {"n": 0}

    @cached()
    def f(x: int) -> int:
        calls["n"] += 1
        return x

    f(1)
    f(x=1)
    assert calls["n"] == 2


def test_exceptions_are_not_cached() -> None:
    calls = {"n": 0}

    @cached()
    def f() -> int:
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError
        return 42

    with pytest.raises(RuntimeError):
        f()
    assert f() == 42
    assert f() == 42
    assert calls["n"] == 2


def test_unhashable_args_raise_type_error() -> None:
    @cached()
    def f(xs: list[int]) -> int:
        return len(xs)

    with pytest.raises(TypeError):
        f([1, 2])


@pytest.mark.parametrize("ttl", [0, -1.0])
def test_invalid_ttl(ttl: float) -> None:
    with pytest.raises(ValueError):
        cached(ttl=ttl)
