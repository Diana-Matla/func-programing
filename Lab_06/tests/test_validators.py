import pytest

from closures import (
    all_of,
    in_range,
    length_between,
    matches,
    non_empty,
    of_type,
    one_of,
    optional,
    positive,
    predicate,
)


class TestInRange:
    def test_inclusive_bounds(self) -> None:
        v = in_range(0, 10)
        assert v(0) is None
        assert v(10) is None
        assert v(5.5) is None
        assert v(-1) == "має бути >= 0, отримано -1"
        assert v(11) == "має бути <= 10, отримано 11"

    def test_exclusive_bounds(self) -> None:
        v = in_range(0, 10, inclusive=False)
        assert v(0) is not None
        assert v(10) is not None
        assert v(0.001) is None

    def test_one_sided(self) -> None:
        assert in_range(min_value=5)(10**9) is None
        assert in_range(max_value=5)(-(10**9)) is None

    def test_incomparable_type(self) -> None:
        assert "не можна порівняти" in str(in_range(0, 1)("x"))

    @pytest.mark.parametrize("args", [(None, None), (5, 1)])
    def test_bad_factory_args(self, args: tuple[int | None, int | None]) -> None:
        with pytest.raises(ValueError):
            in_range(*args)


def test_positive() -> None:
    v = positive()
    assert v(0.01) is None
    assert v(0) is not None
    assert v(-3) is not None


class TestOfType:
    def test_basic(self) -> None:
        v = of_type(int, float)
        assert v(1) is None
        assert v(1.5) is None
        assert v("1") == "очікується int | float, отримано str"

    def test_bool_rejected_by_default(self) -> None:
        assert of_type(int)(True) is not None
        assert of_type(int, allow_bool=True)(True) is None
        assert of_type(bool)(False) is None

    def test_no_types(self) -> None:
        with pytest.raises(ValueError):
            of_type()


def test_non_empty() -> None:
    v = non_empty()
    assert v("a") is None
    assert v([1]) is None
    assert v("   ") is not None
    assert v([]) is not None
    assert v(5) is not None


def test_length_between() -> None:
    v = length_between(2, 4)
    assert v("ab") is None
    assert v("abcd") is None
    assert v("a") is not None
    assert v("abcde") is not None
    assert v(42) is not None
    with pytest.raises(ValueError):
        length_between(5, 1)
    with pytest.raises(ValueError):
        length_between(-1)


def test_matches_fullmatch() -> None:
    v = matches(r"[A-Z]{3}", "коду валюти")
    assert v("USD") is None
    assert v("USDT") == "не відповідає коду валюти"
    assert v("usd") is not None
    assert v(123) is not None


def test_one_of() -> None:
    v = one_of("a", "b")
    assert v("a") is None
    assert v("c") is not None
    with pytest.raises(ValueError):
        one_of()


def test_predicate() -> None:
    even = predicate(lambda x: x % 2 == 0, "має бути парним")
    assert even(4) is None
    assert even(3) == "має бути парним"


def test_all_of_returns_first_error_and_short_circuits() -> None:
    calls: list[str] = []

    def spy(value: object) -> str | None:
        calls.append("spy")
        return None

    v = all_of(of_type(int), in_range(0, 10), spy)
    assert v("x") == "очікується int, отримано str"
    assert v(50) == "має бути <= 10, отримано 50"
    assert calls == []
    assert v(5) is None
    assert calls == ["spy"]


def test_all_of_empty_accepts_everything() -> None:
    assert all_of()(object()) is None


def test_optional() -> None:
    v = optional(in_range(0, 1))
    assert v(None) is None
    assert v(0.5) is None
    assert v(2) is not None
