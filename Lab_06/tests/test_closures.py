from closures import make_counter, make_log_collector, make_logger


def test_counter_keeps_state() -> None:
    c = make_counter(10)
    assert c() == 11
    assert c() == 12


def test_counters_are_independent() -> None:
    a, b = make_counter(), make_counter(100)
    a()
    a()
    assert b() == 101
    assert a() == 3


def test_counter_free_variable_in_closure() -> None:
    c = make_counter(5)
    assert c.__code__.co_freevars == ("value",)
    assert c.__closure__ is not None
    assert c.__closure__[0].cell_contents == 5
    c()
    assert c.__closure__[0].cell_contents == 6


def test_make_logger_injected_sink() -> None:
    lines: list[str] = []
    info = make_logger("INFO", lines.append)
    info("ready")
    assert lines == ["[INFO] ready"]


def test_make_logger_default_print(capsys) -> None:  # type: ignore[no-untyped-def]
    make_logger("X")("hi")
    assert capsys.readouterr().out == "[X] hi\n"


def test_log_collector_shares_state_and_returns_copy() -> None:
    write, read = make_log_collector()
    write("a")
    snapshot = read()
    snapshot.append("hack")
    write("b")
    assert read() == ["a", "b"]


def test_loop_variable_trap_fixed_with_default_arg() -> None:
    wrong = [lambda: i for i in range(3)]
    right = [lambda i=i: i for i in range(3)]
    assert [f() for f in wrong] == [2, 2, 2]
    assert [f() for f in right] == [0, 1, 2]
