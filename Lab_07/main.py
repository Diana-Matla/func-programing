"""Точка входу ЛР 7, варіант 9 - "Фільми та рейтинги".

Приклади запуску:
    python main.py                                   # демо + самоперевірка
    python main.py --top 5 --year-from 2000 --min-rating 8.5
    python main.py sample_data.csv --genre sci-fi --genre drama --top 3
    python main.py --self-test                        # лише швидкі тести (assert)
"""

from __future__ import annotations

import argparse
import io
from collections.abc import Sequence
from functools import partial, reduce
from operator import attrgetter, itemgetter, methodcaller, mul
from pathlib import Path

from core import (
    best_movie,
    clean_and_rank,
    count_by_genre,
    pipeline,
    rank_by_genre,
    total_votes,
    weighted_rating,
)
from loaders import load_movies
from models import Box, Movie

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_SOURCE = BASE_DIR / "sample_data.json"


def print_movies(title: str, movies: Sequence[Movie]) -> None:
    print(f"\n{title}")
    if not movies:
        print("  (порожньо)")
    print("\n".join(f"  {i}. {m}" for i, m in enumerate(movies, start=1)))


def demo_loaders(source: Path) -> None:
    """Однаковий результат для всіх типів джерела (singledispatch)."""
    json_path = source.with_suffix(".json")
    csv_path = source.with_suffix(".csv")
    text = json_path.read_text(encoding="utf-8")
    sources = {
        "str (шлях .json)": str(json_path),
        "Path (.json)": json_path,
        "Path (.csv)": csv_path,
        "str (JSON-текст)": text,
        "str (CSV-текст)": csv_path.read_text(encoding="utf-8"),
        "відкритий файл": io.StringIO(text),
        "list[dict]": load_movies(json_path),
    }
    reference = clean_and_rank(json_path, top=3)
    print("\nsingledispatch: load_movies з різних джерел (Top-3 однаковий?)")
    print(
        "\n".join(
            f"  {name:<18} → {'так' if same else 'НІ'}"
            for name, same in (
                (name, clean_and_rank(src, top=3) == reference)
                for name, src in sources.items()
            )
        )
    )


def demo_operator() -> None:
    """Кілька прикладів itemgetter / attrgetter / methodcaller."""
    row = {"title": "  the MATRIX ", "year": "1999"}
    title = pipeline(
        row, itemgetter("title"), methodcaller("strip"), methodcaller("title")
    )
    movies = clean_and_rank(DEFAULT_SOURCE, top=4)
    print("\noperator:")
    print(f"  itemgetter + methodcaller: {row['title']!r} → {title!r}")
    pairs = list(map(attrgetter("title", "year"), movies))
    print(f"  attrgetter('title', 'year'): {pairs}")
    print(f"  methodcaller('as_dict'): {methodcaller('as_dict')(movies[0])}")


def demo_box() -> None:
    boxes = [Box(2, 2, 2), Box(1, 2, 4), Box(4, 1, 2), Box(1, 1, 1)]
    print("\n@total_ordering для Box (об'єм → площа фронту → w):")
    print("  sorted:", [(b.w, b.h, b.d) for b in sorted(boxes)])
    print(f"  Box(2,2,2) <= Box(1,2,4): {Box(2, 2, 2) <= Box(1, 2, 4)}")
    print(f"  Box(4,1,2) >= Box(1,2,4): {Box(4, 1, 2) >= Box(1, 2, 4)}")


def run_self_checks() -> None:
    """Швидкі тести з розділу 11 методички + перевірки варіанта."""
    square = partial(pow, exp=2)
    cube = partial(pow, exp=3)
    assert square(5) == 25 and cube(2) == 8
    assert reduce(mul, [], 1) == 1
    assert pipeline(2, square, cube) == cube(square(2)) == 64

    def inc(x: int) -> int:
        return x + 1

    def dbl(x: int) -> int:
        return x * 2

    assert pipeline(3, inc, dbl, inc) == 9  # ((3+1)*2)+1

    json_str = DEFAULT_SOURCE.read_text(encoding="utf-8")
    assert load_movies(json_str) == load_movies(DEFAULT_SOURCE)

    rows = [{"a": 1, "b": 2}, {"a": 1, "b": 1}, {"a": 0, "b": 9}]
    assert sorted(rows, key=itemgetter("a", "b")) == [
        {"a": 0, "b": 9},
        {"a": 1, "b": 1},
        {"a": 1, "b": 2},
    ]

    a = Movie("A", "drama", 2000, 8.0, 100)
    b = Movie("B", "drama", 2000, 9.0, 10)
    assert a < b and a <= b and b > a and b >= a and a != b
    assert a.__lt__(42) is NotImplemented
    assert clean_and_rank(DEFAULT_SOURCE, top=0) == []
    print("\n✅ Усі тести пройдено!")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ЛР 7, варіант 9: фільми та рейтинги.")
    parser.add_argument(
        "source",
        nargs="?",
        default=str(DEFAULT_SOURCE),
        help="JSON/CSV файл (за замовчуванням sample_data.json)",
    )
    parser.add_argument("--top", type=int, default=5, help="скільки фільмів у Top-N")
    parser.add_argument("--year-from", type=int, default=None, help="рік від (включно)")
    parser.add_argument("--year-to", type=int, default=None, help="рік до (включно)")
    parser.add_argument(
        "--min-rating", type=float, default=0.0, help="мінімальний рейтинг"
    )
    parser.add_argument("--min-votes", type=int, default=0, help="мінімум голосів")
    parser.add_argument(
        "--genre", action="append", default=None, help="жанр (можна кілька разів)"
    )
    parser.add_argument("--self-test", action="store_true", help="лише самоперевірка")
    args = parser.parse_args(argv)
    if args.top < 0:
        parser.error("--top має бути >= 0")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    if args.self_test:
        run_self_checks()
        return 0

    source = Path(args.source)
    try:
        top = clean_and_rank(
            source,
            top=args.top,
            year_from=args.year_from,
            year_to=args.year_to,
            min_rating=args.min_rating,
            min_votes=args.min_votes,
            genres=args.genre,
        )
        everything = clean_and_rank(source, top=10**9)
    except (OSError, ValueError) as e:
        print(f"Помилка завантаження: {e}")
        return 1

    filters = ", ".join(
        f"{name} {value}"
        for name, value in (
            ("рік від", args.year_from),
            ("рік до", args.year_to),
            ("рейтинг ≥", args.min_rating or None),
            ("голосів ≥", args.min_votes or None),
            ("жанри", args.genre),
        )
        if value is not None
    )
    print(f"=== ЛР 7, варіант 9: фільми та рейтинги ({source.name}) ===")
    print_movies(f"Top-{args.top} ({filters or 'без фільтрів'}):", top)

    best = best_movie(everything)
    print("\nАгрегації (reduce) по всьому каталогу:")
    votes = f"{total_votes(everything):_}".replace("_", " ")
    print(f"  фільмів: {len(everything)}, голосів разом: {votes}")
    print(f"  зважений за голосами рейтинг: {weighted_rating(everything)}")
    print(f"  за жанрами: {count_by_genre(everything)}")
    print(f"  найкращий (max за total_ordering): {best.title if best else '-'}")

    print_movies(
        "Сортування genre ↑, rating ↓, title ↑ (перші 6):",
        rank_by_genre(everything)[:6],
    )

    if all(source.with_suffix(s).exists() for s in (".json", ".csv")):
        demo_loaders(source)
    demo_operator()
    demo_box()
    run_self_checks()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
