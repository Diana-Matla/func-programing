"""Тести композиції декораторів та сервісів з main.py (усі залежності фейкові)."""

import pytest

from closures import make_counter, make_log_collector, positive
from decorators import ValidationError, cached, retries, timed, validate
from main import build_services, main


def fake_clock():  # type: ignore[no-untyped-def]
    tick = make_counter(-1)
    return lambda: float(tick())  # 0, 1, 2, ... секунд


def test_timed_outside_validate_logs_rejected_calls() -> None:
    write, read = make_log_collector()

    @timed("f", unit="s", logger=write, clock=fake_clock())
    @validate({"x": positive()})
    def f(x: int) -> int:
        return x

    with pytest.raises(ValidationError):
        f(-1)
    assert read() == ["[timed] f took 1.000 s"]


def test_validate_outside_timed_skips_timing_for_rejected_calls() -> None:
    write, read = make_log_collector()

    @validate({"x": positive()})
    @timed("f", logger=write, clock=fake_clock())
    def f(x: int) -> int:
        return x

    with pytest.raises(ValidationError):
        f(-1)
    assert read() == []
    f(1)
    assert len(read()) == 1


def test_validate_before_cache_does_not_cache_invalid_input() -> None:
    calls = {"n": 0}

    @validate({"x": positive()})
    @cached()
    def f(x: int) -> int:
        calls["n"] += 1
        return x

    with pytest.raises(ValidationError):
        f(-1)
    f(2)
    f(2)
    assert calls["n"] == 1


def test_validation_error_is_not_retried() -> None:
    calls = {"n": 0}

    @retries(attempts=5, sleep=lambda _: None)
    @validate({"x": positive()})
    def f(x: int) -> int:
        calls["n"] += 1
        return x

    # ValidationError - підклас ValueError/Exception, тому exceptions=(Exception,)
    # повторив би її; але сама функція жодного разу не викликалась
    with pytest.raises(ValidationError):
        f(-1)
    assert calls["n"] == 0


def make_services(provider=None):  # type: ignore[no-untyped-def]
    write, read = make_log_collector()
    sleeps: list[float] = []
    errors: list[ValidationError] = []
    svc = build_services(
        logger=write,
        clock=fake_clock(),
        sleep=sleeps.append,
        time_fn=lambda: 0.0,
        rate_provider=provider,
        on_error=errors.append,
    )
    return svc, read, sleeps, errors


def test_bmi_valid_and_invalid() -> None:
    svc, _, _, errors = make_services()
    assert svc.bmi(70, 1.75) == 22.9
    with pytest.raises(ValidationError):
        svc.bmi(0, 1.75)
    with pytest.raises(ValidationError) as exc:
        svc.bmi(400, 0.5)
    assert exc.value.errors[0].param == "return"
    assert len(errors) == 2


def test_register_user_collects_all_errors() -> None:
    svc, _, _, _ = make_services()
    assert svc.register_user("olena_k", 21, "o@ex.com")["role"] == "user"
    with pytest.raises(ValidationError) as exc:
        svc.register_user("A!", 10, "bad", role="root")
    assert [e.param for e in exc.value.errors] == ["username", "age", "email", "role"]


@pytest.mark.parametrize(
    ("price", "percent", "ok"),
    [
        (100, 0, True),
        (100, 100, True),
        (100, 101, False),
        (0, 10, False),
        (-1, 5, False),
    ],
)
def test_apply_discount_boundaries(price: float, percent: float, ok: bool) -> None:
    svc, _, _, _ = make_services()
    if ok:
        assert svc.apply_discount(price, percent) >= 0
    else:
        with pytest.raises(ValidationError):
            svc.apply_discount(price, percent)


def test_exchange_rate_retries_then_caches() -> None:
    calls = make_counter()

    def provider(currency: str) -> float:
        if calls() <= 2:
            raise ConnectionError("down")
        return 41.5

    svc, read, sleeps, _ = make_services(provider)
    assert svc.exchange_rate("USD") == 41.5
    assert sleeps == pytest.approx([0.05, 0.1])  # без реального сну
    assert svc.exchange_rate("USD") == 41.5  # з кешу, provider не викликаний
    assert calls() == 4  # 3 виклики provider + цей
    assert any("attempt 2 failed" in line for line in read())


def test_exchange_rate_invalid_currency_never_hits_provider() -> None:
    hits: list[str] = []
    svc, _, _, _ = make_services(lambda c: hits.append(c) or 1.0)  # type: ignore[func-returns-value]
    with pytest.raises(ValidationError):
        svc.exchange_rate("usd")
    assert hits == []


def test_main_demo_runs(capsys: pytest.CaptureFixture[str]) -> None:
    sleeps: list[float] = []
    assert main([], sleep=sleeps.append) == 0
    assert sleeps == pytest.approx([0.05, 0.1])  # реального сну немає
    out = capsys.readouterr().out
    assert "Відхилено викликів (лічильник-замикання): 6" in out


def test_main_cli_valid_and_invalid(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--weight", "70", "--height", "1.75"]) == 0
    assert "ІМТ = 22.9" in capsys.readouterr().out
    assert main(["--weight", "-5", "--height", "1.75"]) == 1
    assert "Некоректні дані" in capsys.readouterr().out


def test_main_cli_requires_both_args() -> None:
    with pytest.raises(SystemExit):
        main(["--weight", "70"])
