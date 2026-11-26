import pytest

from main import main


def test_main_runs(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(
        [
            "--shifts",
            "A,B,B",
            "--days",
            "4",
            "--start",
            "2026-12-01",
            "--until",
            "2026-12-02",
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "День   1 | 01.12.2026 (Вт) | A" in out
    assert "'B': дні 2-3" in out


def test_main_empty_shifts(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--shifts", ""]) == 0
    assert "порожній" in capsys.readouterr().out


@pytest.mark.parametrize("bad", [["--days", "-1"], ["--window", "0"]])
def test_main_rejects_bad_args(bad: list[str]) -> None:
    with pytest.raises(SystemExit):
        main(bad)
