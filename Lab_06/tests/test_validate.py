import pytest

from closures import in_range, make_log_collector, matches, of_type, positive
from decorators import FieldError, ValidationError, validate


def make_spy():  # type: ignore[no-untyped-def]
    calls: list[tuple[object, ...]] = []

    @validate({"x": [of_type(int), in_range(0, 10)], "name": matches(r"[a-z]+")})
    def f(x: int, name: str = "abc") -> str:
        """Doc of f."""
        calls.append((x, name))
        return f"{name}:{x}"

    return f, calls


def test_valid_call_passes_through() -> None:
    f, calls = make_spy()
    assert f(5, "ok") == "ok:5"
    assert f(x=0) == "abc:0"
    assert calls == [(5, "ok"), (0, "abc")]


def test_invalid_call_raises_and_function_not_called() -> None:
    f, calls = make_spy()
    with pytest.raises(ValidationError) as exc:
        f(11, "ok")
    assert calls == []
    assert exc.value.func_name == "f"
    assert exc.value.errors == (FieldError("x", 11, "має бути <= 10, отримано 11"),)
    assert isinstance(exc.value, ValueError)


def test_first_failing_validator_per_param() -> None:
    f, _ = make_spy()
    with pytest.raises(ValidationError) as exc:
        f("5", "ok")  # type: ignore[arg-type]
    assert exc.value.errors[0].message == "очікується int, отримано str"


def test_stops_at_first_param_by_default() -> None:
    f, _ = make_spy()
    with pytest.raises(ValidationError) as exc:
        f(-1, "BAD")
    assert [e.param for e in exc.value.errors] == ["x"]


def test_collect_all() -> None:
    @validate({"a": positive(), "b": positive(), "c": positive()}, collect_all=True)
    def g(a: int, b: int, c: int) -> int:
        return a + b + c

    with pytest.raises(ValidationError) as exc:
        g(-1, 2, -3)
    assert [e.param for e in exc.value.errors] == ["a", "c"]
    assert "a=-1" in str(exc.value) and "c=-3" in str(exc.value)


def test_kwargs_and_positional_are_equivalent() -> None:
    f, _ = make_spy()
    for call in (lambda: f(50), lambda: f(x=50), lambda: f(name="ok", x=50)):
        with pytest.raises(ValidationError):
            call()


def test_default_values_are_validated() -> None:
    @validate({"limit": in_range(1, 100)})
    def h(limit: int = 0) -> int:
        return limit

    with pytest.raises(ValidationError):
        h()
    assert h(5) == 5


def test_result_validator() -> None:
    @validate(result=in_range(0))
    def sub(a: int, b: int) -> int:
        return a - b

    assert sub(5, 3) == 2
    with pytest.raises(ValidationError) as exc:
        sub(3, 5)
    assert exc.value.errors == (FieldError("return", -2, "має бути >= 0, отримано -2"),)


def test_custom_callable_validator() -> None:
    def even(v: object) -> str | None:
        return None if isinstance(v, int) and v % 2 == 0 else "має бути парним"

    @validate({"n": even})
    def half(n: int) -> int:
        return n // 2

    assert half(8) == 4
    with pytest.raises(ValidationError, match="парним"):
        half(7)


def test_no_rules_is_transparent() -> None:
    @validate()
    def ident(x: int) -> int:
        return x

    assert ident(3) == 3


def test_unknown_param_rejected_at_decoration_time() -> None:
    with pytest.raises(ValueError, match="typo"):

        @validate({"typo": positive()})
        def k(x: int) -> int:
            return x


def test_wrong_arity_raises_type_error() -> None:
    f, _ = make_spy()
    with pytest.raises(TypeError):
        f()  # type: ignore[call-arg]


def test_logger_and_on_error_injected() -> None:
    write, read = make_log_collector()
    seen: list[ValidationError] = []

    @validate({"x": positive()}, logger=write, on_error=seen.append)
    def p(x: int) -> int:
        return x

    p(1)
    assert read() == [] and seen == []
    with pytest.raises(ValidationError):
        p(-1)
    assert read() == ["[validate] rejected p: x=-1: має бути > 0, отримано -1"]
    assert len(seen) == 1 and seen[0].errors[0].param == "x"


def test_var_args_validation() -> None:
    @validate({"values": lambda vs: None if vs else "потрібен хоча б один аргумент"})
    def total(*values: int) -> int:
        return sum(values)

    assert total(1, 2) == 3
    with pytest.raises(ValidationError):
        total()
