"""Тести ЛР 7, варіант 9: pipeline, partial, reduce, operator, singledispatch,
total_ordering (усі оператори порівняння) та конвеєр clean_and_rank."""

from __future__ import annotations

import io
import json
from functools import partial, reduce
from operator import attrgetter, itemgetter, methodcaller, mul
from pathlib import Path
from typing import Any

import pytest

from core import (
    all_of,
    best_movie,
    build_filter,
    clean_and_rank,
    clean_genre,
    clean_title,
    compose,
    count_by_genre,
    filt,
    genre_in,
    mapf,
    normalize_movie,
    pipeline,
    rank_by_genre,
    rank_movies,
    rank_records,
    rating_at_least,
    to_float,
    to_int,
    top_n,
    total_votes,
    try_normalize,
    weighted_rating,
    year_between,
)
from loaders import load_movies, open_text, parse_csv, parse_text
from main import main
from models import Box, Movie

DATA_DIR = Path(__file__).resolve().parent.parent
SAMPLE_JSON = DATA_DIR / "sample_data.json"
SAMPLE_CSV = DATA_DIR / "sample_data.csv"

RAW: list[dict[str, Any]] = [
    {
        "title": "  the dark knight ",
        "genre": "Action",
        "year": "2008",
        "rating": "9.0",
        "votes": "2 900 000",
    },
    {
        "title": "inception",
        "genre": " Sci-Fi ",
        "year": 2010,
        "rating": 8.8,
        "votes": "2,600,000",
    },
    {
        "title": "old movie",
        "genre": "drama",
        "year": "1950",
        "rating": "8.0",
        "votes": "100000",
    },
    {
        "title": "bad film",
        "genre": "comedy",
        "year": "2015",
        "rating": "4.1",
        "votes": "5000",
    },
]


def movie(title: str = "X", rating: float = 8.0, votes: int = 100, **kw: Any) -> Movie:
    return Movie(
        title=title,
        genre=kw.get("genre", "drama"),
        year=kw.get("year", 2000),
        rating=rating,
        votes=votes,
    )


# ==========================================================================
# pipeline / compose / reduce
# ==========================================================================
def inc(x: int) -> int:
    return x + 1


def dbl(x: int) -> int:
    return x * 2


class TestPipeline:
    def test_sequential_order(self) -> None:
        assert pipeline(3, inc, dbl, inc) == 9  # ((3+1)*2)+1

    def test_no_funcs_returns_value(self) -> None:
        assert pipeline(42) == 42

    def test_with_partials(self) -> None:
        square, cube = partial(pow, exp=2), partial(pow, exp=3)
        assert pipeline(2, square, cube) == cube(square(2)) == 64

    def test_compose(self) -> None:
        f = compose(inc, dbl)
        assert f(3) == 8
        assert compose()(5) == 5

    def test_reduce_initial_value(self) -> None:
        assert reduce(mul, [], 1) == 1
        assert reduce(mul, range(1, 6), 1) == 120


# ==========================================================================
# partial / HOF-цеглини
# ==========================================================================
class TestPartialHelpers:
    def test_mapf_filt_are_partials(self) -> None:
        assert isinstance(mapf(inc), partial)
        assert list(mapf(inc)([1, 2])) == [2, 3]
        assert list(filt(partial(int.__lt__, 1))([1, 2, 3])) == [2, 3]

    def test_mapf_is_lazy(self) -> None:
        calls: list[int] = []
        it = mapf(calls.append)([1, 2, 3])
        assert calls == []
        next(it)
        assert calls == [1]

    def test_top_n(self) -> None:
        assert top_n(2)(iter([5, 6, 7])) == [5, 6]
        assert top_n(0)([1]) == []
        assert top_n(10)([1]) == [1]
        with pytest.raises(ValueError):
            top_n(-1)

    def test_partial_filters(self) -> None:
        after_2000 = partial(year_between, start=2000)
        good = partial(rating_at_least, threshold=8.5)
        assert after_2000(movie(year=2000)) and not after_2000(movie(year=1999))
        assert good(movie(rating=8.5)) and not good(movie(rating=8.4))
        assert year_between(movie(year=1), None, None)

    def test_genre_in_partial(self) -> None:
        sci = partial(genre_in, genres=frozenset({"sci-fi"}))
        assert sci(movie(genre="sci-fi")) and not sci(movie(genre="drama"))

    def test_all_of_via_reduce(self) -> None:
        pred = all_of(lambda m: m.rating > 5, lambda m: m.votes > 10)
        assert pred(movie(rating=6, votes=11))
        assert not pred(movie(rating=6, votes=1))
        assert all_of()(movie())

    def test_build_filter(self) -> None:
        pred = build_filter(
            year_from=2000,
            year_to=2010,
            min_rating=8.0,
            min_votes=50,
            genres=[" Drama "],
        )
        assert pred(movie(year=2005, rating=8.0, votes=50, genre="drama"))
        assert not pred(movie(year=2011, rating=9, votes=500, genre="drama"))
        assert not pred(movie(year=2005, rating=9, votes=500, genre="comedy"))
        assert not pred(movie(year=2005, rating=9, votes=10, genre="drama"))

    def test_open_text_partial(self, tmp_path: Path) -> None:
        assert isinstance(open_text, partial)
        p = tmp_path / "x.txt"
        p.write_text("привіт", encoding="utf-8")
        with open_text(p) as f:
            assert f.read() == "привіт"


# ==========================================================================
# operator і нормалізація
# ==========================================================================
class TestOperatorAndNormalization:
    def test_itemgetter_multi_key_sort(self) -> None:
        rows = [{"a": 1, "b": 2}, {"a": 1, "b": 1}, {"a": 0, "b": 9}]
        assert sorted(rows, key=itemgetter("a", "b")) == [
            {"a": 0, "b": 9},
            {"a": 1, "b": 1},
            {"a": 1, "b": 2},
        ]

    def test_methodcaller_chain(self) -> None:
        strip, title = methodcaller("strip"), methodcaller("title")
        assert title(strip("  aLiCe ")) == "Alice"

    def test_attrgetter(self) -> None:
        ms = [movie("B", year=2010), movie("A", year=1990)]
        assert [m.title for m in sorted(ms, key=attrgetter("year"))] == ["A", "B"]
        assert attrgetter("title", "year")(ms[0]) == ("B", 2010)

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("  the   dark knight ", "The Dark Knight"),
            ("schindler's list", "Schindler's List"),
            ("THE GODFATHER", "The Godfather"),
        ],
    )
    def test_clean_title(self, raw: str, expected: str) -> None:
        assert clean_title(raw) == expected

    def test_clean_genre(self) -> None:
        assert clean_genre("  Sci-Fi ") == "sci-fi"
        assert clean_genre("Science   Fiction") == "science fiction"

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("2 900 000", 2_900_000),
            ("2,000,000", 2_000_000),
            ("1_000", 1000),
            (1994, 1994),
            ("1994.0", 1994),
        ],
    )
    def test_to_int(self, raw: Any, expected: int) -> None:
        assert to_int(raw) == expected

    def test_to_float_decimal_comma(self) -> None:
        assert to_float("8,5") == 8.5
        assert to_float(" 9.1 ") == 9.1

    def test_normalize_movie(self) -> None:
        assert normalize_movie(RAW[0]) == Movie(
            "The Dark Knight", "action", 2008, 9.0, 2_900_000
        )
        m = normalize_movie(RAW[1])
        assert (m.genre, m.year, m.votes) == ("sci-fi", 2010, 2_600_000)

    def test_normalize_does_not_mutate_input(self) -> None:
        raw = dict(RAW[0])
        normalize_movie(raw)
        assert raw == RAW[0]

    @pytest.mark.parametrize(
        "bad",
        [
            {"genre": "x", "year": 1, "rating": 1, "votes": 1},  # без title
            {**RAW[0], "rating": "abc"},
            {**RAW[0], "rating": "11"},
            {**RAW[0], "title": "   "},
            {**RAW[0], "year": None},
        ],
    )
    def test_normalize_invalid(self, bad: dict[str, Any]) -> None:
        with pytest.raises(ValueError):
            normalize_movie(bad)
        assert try_normalize(bad) is None


# ==========================================================================
# singledispatch: load_movies
# ==========================================================================
class TestLoadMovies:
    def test_json_string_equals_path(self, tmp_path: Path) -> None:
        json_str = '[{"title":"x","genre":"d","year":2000,"rating":8,"votes":1}]'
        p = tmp_path / "tmp.json"
        p.write_text(json_str, encoding="utf-8")
        assert load_movies(json_str) == load_movies(p) == load_movies(str(p))

    def test_all_sources_same_result(self) -> None:
        text = SAMPLE_JSON.read_text(encoding="utf-8")
        reference = clean_and_rank(SAMPLE_JSON, top=100)
        sources: list[Any] = [
            str(SAMPLE_JSON),
            SAMPLE_JSON,
            SAMPLE_CSV,
            str(SAMPLE_CSV),
            text,
            SAMPLE_CSV.read_text(encoding="utf-8"),
            io.StringIO(text),
            load_movies(SAMPLE_JSON),
            tuple(load_movies(SAMPLE_JSON)),
            reference,
        ]
        assert all(clean_and_rank(src, top=100) == reference for src in sources)
        assert len(reference) == 15

    def test_real_open_file(self) -> None:
        with open(SAMPLE_CSV, encoding="utf-8", newline="") as f:
            assert len(load_movies(f)) == 15

    def test_json_with_movies_key(self) -> None:
        assert load_movies(json.dumps({"movies": [{"title": "a"}]})) == [{"title": "a"}]

    def test_csv_text(self) -> None:
        text = "title, genre, year, rating, votes\nCoco, animation, 2017, 8.4, 600000\n"
        assert (
            parse_text(text)
            == load_movies(text)
            == [
                {
                    "title": "Coco",
                    "genre": "animation",
                    "year": "2017",
                    "rating": "8.4",
                    "votes": "600000",
                }
            ]
        )

    def test_empty_sources(self) -> None:
        assert load_movies("") == []
        assert load_movies("   ") == []
        assert load_movies([]) == []
        assert load_movies(io.StringIO("")) == []
        assert parse_csv("title,genre\n") == []

    def test_list_is_copied_not_mutated(self) -> None:
        src = [{"title": "a"}]
        out = load_movies(src)
        out[0]["title"] = "changed"
        assert src == [{"title": "a"}]

    def test_movie_objects_accepted(self) -> None:
        assert load_movies([movie("A")])[0]["title"] == "A"

    @pytest.mark.parametrize("bad", [42, 3.14, None, {"title": "x"}, b"[]"])
    def test_unsupported_type(self, bad: object) -> None:
        with pytest.raises(TypeError, match="Unsupported type"):
            load_movies(bad)

    @pytest.mark.parametrize("bad", ['{"a": 1}', "[1, 2]", [1, 2], ["x"]])
    def test_bad_shape(self, bad: Any) -> None:
        with pytest.raises(ValueError):
            load_movies(bad)

    def test_unsupported_suffix(self, tmp_path: Path) -> None:
        p = tmp_path / "data.xml"
        p.write_text("<x/>", encoding="utf-8")
        with pytest.raises(ValueError, match="розширення"):
            load_movies(p)

    def test_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            load_movies(tmp_path / "nope.json")

    def test_registry(self) -> None:
        registered = set(load_movies.registry)
        assert {object, str, Path, io.TextIOBase, list, tuple} <= registered


# ==========================================================================
# total_ordering
# ==========================================================================
class TestMovieOrdering:
    low = movie("Low", rating=7.0, votes=10)
    high = movie("High", rating=9.0, votes=10)

    def test_all_six_operators(self) -> None:
        a, b = self.low, self.high
        assert a < b and a <= b and not a > b and not a >= b
        assert b > a and b >= a and a != b and (a == b) is False

    def test_equal_movies(self) -> None:
        a, b = movie("Same"), movie("Same")
        assert a == b and a <= b and a >= b and not a < b and not a > b
        assert hash(a) == hash(b)
        assert len({a, b}) == 1

    def test_votes_break_rating_ties(self) -> None:
        assert movie("A", 8.0, 100) < movie("B", 8.0, 200)

    def test_title_breaks_full_ties_alphabetically_first_is_better(self) -> None:
        assert movie("Alpha") > movie("Beta")
        assert movie("alpha") == movie("ALPHA")  # регістр не важливий

    def test_not_implemented_for_foreign_types(self) -> None:
        m = movie()
        assert m.__eq__(5) is NotImplemented
        assert m.__lt__("x") is NotImplemented
        assert m != 5
        with pytest.raises(TypeError):
            _ = m < 5  # type: ignore[operator]
        with pytest.raises(TypeError):
            _ = m >= "x"  # type: ignore[operator]

    def test_sorted_max_min(self) -> None:
        ms = [movie("B", 8.0, 5), movie("A", 9.0, 1), movie("C", 8.0, 5)]
        assert [m.title for m in sorted(ms, reverse=True)] == ["A", "B", "C"]
        assert max(ms).title == "A"
        assert min(ms).title == "C"

    def test_frozen(self) -> None:
        with pytest.raises(AttributeError):
            movie().rating = 1.0  # type: ignore[misc]


class TestBoxOrdering:
    def test_by_volume_then_front_then_w(self) -> None:
        boxes = [Box(2, 2, 2), Box(1, 2, 4), Box(4, 1, 2), Box(1, 1, 1)]
        assert sorted(boxes) == [Box(1, 1, 1), Box(1, 2, 4), Box(2, 2, 2), Box(4, 1, 2)]

    def test_operators(self) -> None:
        a, b = Box(1, 2, 4), Box(2, 2, 2)  # той самий об'єм 8, площа 2 < 4
        assert a < b and a <= b and b > a and b >= a and a != b
        assert Box(1, 2, 3) < Box(2, 1, 3)  # той самий об'єм і площа, w менше
        assert Box(1, 2, 3) == Box(1, 2, 3)

    def test_not_implemented(self) -> None:
        assert Box(1, 1, 1).__lt__(movie()) is NotImplemented
        with pytest.raises(TypeError):
            _ = Box(1, 1, 1) <= movie()  # type: ignore[operator]


# ==========================================================================
# Сортування, агрегації, головна функція
# ==========================================================================
class TestRankingAndAggregates:
    movies = [
        movie("B", 8.0, 50, genre="drama"),
        movie("A", 9.0, 10, genre="sci-fi"),
        movie("C", 8.0, 50, genre="drama"),
        movie("D", 8.0, 70, genre="action"),
    ]

    def test_rank_movies(self) -> None:
        assert [m.title for m in rank_movies(self.movies)] == ["A", "D", "B", "C"]

    def test_rank_records_matches_total_ordering(self) -> None:
        rows = [m.as_dict() for m in self.movies]
        assert [r["title"] for r in rank_records(rows)] == ["A", "D", "B", "C"]

    def test_rank_by_genre(self) -> None:
        assert [m.title for m in rank_by_genre(self.movies)] == ["D", "B", "C", "A"]

    def test_aggregates(self) -> None:
        assert total_votes(self.movies) == 180
        assert (
            weighted_rating([movie(rating=8, votes=1), movie(rating=10, votes=3)])
            == 9.5
        )
        assert count_by_genre(self.movies) == {"drama": 2, "sci-fi": 1, "action": 1}
        assert best_movie(self.movies) == movie("A", 9.0, 10)

    def test_aggregates_empty(self) -> None:
        assert total_votes([]) == 0
        assert weighted_rating([]) == 0.0
        assert count_by_genre([]) == {}
        assert best_movie([]) is None


class TestCleanAndRank:
    def test_top_n_with_filters(self) -> None:
        top = clean_and_rank(RAW, top=2, year_from=2000, min_rating=8.0)
        assert [m.title for m in top] == ["The Dark Knight", "Inception"]

    def test_sample_data(self) -> None:
        top = clean_and_rank(SAMPLE_JSON, top=3, year_from=2000, min_rating=8.5)
        assert [m.title for m in top] == [
            "The Dark Knight",
            "Inception",
            "Interstellar",
        ]

    def test_genre_filter_normalized(self) -> None:
        top = clean_and_rank(SAMPLE_CSV, top=10, genres=["SCI-FI"])
        assert {m.genre for m in top} == {"sci-fi"} and len(top) == 4

    def test_year_range(self) -> None:
        top = clean_and_rank(SAMPLE_JSON, top=100, year_from=2014, year_to=2014)
        assert sorted(m.title for m in top) == ["Interstellar", "Whiplash"]

    def test_edge_cases(self) -> None:
        assert clean_and_rank(RAW, top=0) == []
        assert clean_and_rank([], top=5) == []
        assert clean_and_rank(RAW, top=5, min_rating=10) == []
        assert len(clean_and_rank(RAW, top=100)) == len(RAW)
        with pytest.raises(ValueError):
            clean_and_rank(RAW, top=-1)

    def test_invalid_records(self) -> None:
        dirty = [*RAW, {"title": "broken", "rating": "?"}]
        with pytest.raises(ValueError):
            clean_and_rank(dirty)
        assert len(clean_and_rank(dirty, top=100, skip_invalid=True)) == len(RAW)

    def test_input_not_mutated(self) -> None:
        snapshot = [dict(r) for r in RAW]
        clean_and_rank(RAW, top=2)
        assert snapshot == RAW


# ==========================================================================
# main.py
# ==========================================================================
def test_main_demo(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--top", "3", "--year-from", "2000"]) == 0
    out = capsys.readouterr().out
    assert "1. The Dark Knight (2008)" in out
    assert "✅ Усі тести пройдено!" in out
    assert "→ НІ" not in out


def test_main_self_test(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--self-test"]) == 0
    assert "✅" in capsys.readouterr().out


def test_main_bad_source(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path / "missing.json")]) == 1
    assert "Помилка" in capsys.readouterr().out


def test_main_negative_top() -> None:
    with pytest.raises(SystemExit):
        main(["--top", "-1"])
