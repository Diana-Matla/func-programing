"""Функціональний конвеєр на partial + reduce + operator (ЛР 7, варіант 9).

Сирі записи → нормалізація → фільтри (partial) → рейтинг (total_ordering) → Top-N.
Без явних циклів і без мутації: тільки map/filter/sorted/reduce та нові об'єкти.
"""

from __future__ import annotations

import re
import string
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from functools import partial, reduce
from itertools import islice
from operator import add, attrgetter, itemgetter, methodcaller, mul
from typing import Any, TypeVar

from loaders import load_movies
from models import Movie

T = TypeVar("T")
U = TypeVar("U")

Predicate = Callable[[Movie], bool]


# ==========================================================================
# pipeline та HOF-цеглини
# ==========================================================================
def pipeline(value: Any, *funcs: Callable[[Any], Any]) -> Any:
    """Пропустити значення крізь функції зліва направо: f3(f2(f1(value)))."""
    return reduce(lambda acc, f: f(acc), funcs, value)


def compose(*funcs: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Зібрати конвеєр у функцію: compose(f, g)(x) == g(f(x))."""
    return lambda x: pipeline(x, *funcs)


def mapf(fn: Callable[[T], U]) -> Callable[[Iterable[T]], Iterator[U]]:
    """mapf(fn)(iterable) == map(fn, iterable)."""
    return partial(map, fn)


def filt(pred: Callable[[T], bool]) -> Callable[[Iterable[T]], Iterator[T]]:
    """filt(pred)(iterable) == filter(pred, iterable)."""
    return partial(filter, pred)


def top_n(n: int) -> Callable[[Iterable[T]], list[T]]:
    """Функція, що бере перші ``n`` елементів (ліниво, без зайвого list)."""
    if n < 0:
        raise ValueError(f"top має бути >= 0, отримано {n}")
    return lambda it: list(islice(it, n))


# ==========================================================================
# operator: гетери та методи без лямбд
# ==========================================================================
get_title = itemgetter("title")
get_genre = itemgetter("genre")
get_year = itemgetter("year")
get_rating = itemgetter("rating")
get_votes = itemgetter("votes")
get_fields = itemgetter("title", "genre", "year", "rating", "votes")

strip = methodcaller("strip")
lower = methodcaller("lower")
split_words = methodcaller("split")

# partial: прибрати роздільники тисяч у "1 234 567", "2,000,000", "1_000"
remove_separators: Callable[[str], str] = partial(re.sub, r"[\s,_]", "")


def clean_title(value: Any) -> str:
    """'  the   dark knight ' -> 'The Dark Knight'.

    ``string.capwords`` замість ``str.title``: title() псує апострофи
    ("Schindler'S List"), capwords - ні, і ще стискає пробіли.
    """
    result: str = pipeline(value, str, strip, string.capwords)
    return result


def clean_genre(value: Any) -> str:
    """'  Sci-Fi ' -> 'sci-fi'."""
    result: str = pipeline(value, str, strip, split_words, " ".join, lower)
    return result


def to_int(value: Any) -> int:
    result: int = pipeline(value, str, remove_separators, float, int)
    return result


def to_float(value: Any) -> float:
    result: float = pipeline(
        value, str, strip, methodcaller("replace", ",", "."), float
    )
    return result


def normalize_movie(raw: Mapping[str, Any]) -> Movie:
    """Сирий запис → ``Movie``. Кидає ValueError з поясненням при поганих даних."""
    try:
        title, genre, year, rating, votes = get_fields(raw)
        movie = Movie(
            title=clean_title(title),
            genre=clean_genre(genre),
            year=to_int(year),
            rating=to_float(rating),
            votes=to_int(votes),
        )
    except KeyError as e:
        raise ValueError(f"Відсутнє поле {e.args[0]!r} у записі {dict(raw)!r}") from e
    except (TypeError, ValueError) as e:
        raise ValueError(f"Некоректний запис {dict(raw)!r}: {e}") from e
    if not movie.title:
        raise ValueError(f"Порожня назва у записі {dict(raw)!r}")
    if not 0 <= movie.rating <= 10:
        raise ValueError(f"Рейтинг поза межами 0..10: {movie.rating}")
    return movie


def try_normalize(raw: Mapping[str, Any]) -> Movie | None:
    """Як ``normalize_movie``, але повертає None замість винятку."""
    try:
        return normalize_movie(raw)
    except ValueError:
        return None


# ==========================================================================
# Фільтри: загальні функції + налаштування через partial
# ==========================================================================
def year_between(
    movie: Movie, start: int | None = None, end: int | None = None
) -> bool:
    return (start is None or movie.year >= start) and (end is None or movie.year <= end)


def rating_at_least(movie: Movie, threshold: float) -> bool:
    return movie.rating >= threshold


def votes_at_least(movie: Movie, threshold: int) -> bool:
    return movie.votes >= threshold


def genre_in(movie: Movie, genres: frozenset[str]) -> bool:
    return movie.genre in genres


def all_of(*preds: Predicate) -> Predicate:
    """Об'єднати предикати через reduce: True, якщо виконуються всі."""
    return lambda m: reduce(lambda ok, p: ok and p(m), preds, True)


def build_filter(
    *,
    year_from: int | None = None,
    year_to: int | None = None,
    min_rating: float = 0.0,
    min_votes: int = 0,
    genres: Iterable[str] | None = None,
) -> Predicate:
    """Зібрати предикат із налаштованих через partial фільтрів."""
    preds: list[Predicate] = [
        partial(year_between, start=year_from, end=year_to),
        partial(rating_at_least, threshold=min_rating),
        partial(votes_at_least, threshold=min_votes),
    ]
    wanted = frozenset(map(clean_genre, genres or ()))
    extra: list[Predicate] = [partial(genre_in, genres=wanted)] if wanted else []
    return all_of(*preds, *extra)


# ==========================================================================
# Сортування
# ==========================================================================
rank_movies: Callable[[Iterable[Movie]], list[Movie]] = partial(sorted, reverse=True)
"""Рейтинг через @total_ordering класу Movie: rating ↓, votes ↓, title ↑."""


def rank_records(rows: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Той самий рейтинг для словників через itemgetter.

    itemgetter не вміє "мінус", тож використовуємо стабільність sorted:
    сортуємо від найменш важливого ключа до найважливішого.
    """
    result: list[Mapping[str, Any]] = pipeline(
        rows,
        partial(sorted, key=compose(get_title, methodcaller("casefold"))),  # title ↑
        partial(sorted, key=itemgetter("rating", "votes"), reverse=True),  # ↓ ↓
    )
    return result


def rank_by_genre(movies: Iterable[Movie]) -> list[Movie]:
    """Багатокритеріальне сортування (genre ↑, rating ↓, title ↑) через attrgetter."""
    result: list[Movie] = pipeline(
        movies,
        partial(sorted, key=attrgetter("title")),
        partial(sorted, key=attrgetter("rating"), reverse=True),
        partial(sorted, key=attrgetter("genre")),
    )
    return result


# ==========================================================================
# Агрегації через reduce
# ==========================================================================
def total_votes(movies: Iterable[Movie]) -> int:
    return reduce(add, map(attrgetter("votes"), movies), 0)


def weighted_rating(movies: Sequence[Movie]) -> float:
    """Середній рейтинг, зважений за кількістю голосів."""
    votes = total_votes(movies)
    if votes == 0:
        return 0.0
    weighted = reduce(
        add,
        map(mul, map(attrgetter("rating"), movies), map(attrgetter("votes"), movies)),
        0.0,
    )
    return round(weighted / votes, 2)


def count_by_genre(movies: Iterable[Movie]) -> dict[str, int]:
    """Кількість фільмів за жанрами - reduce без мутації (новий dict на кроці)."""
    return reduce(lambda acc, m: {**acc, m.genre: acc.get(m.genre, 0) + 1}, movies, {})


def best_movie(movies: Iterable[Movie]) -> Movie | None:
    """Найкращий фільм за порядком total_ordering (max через reduce)."""

    def better(best: Movie | None, candidate: Movie) -> Movie | None:
        return candidate if best is None or candidate > best else best

    return reduce(better, movies, None)


# ==========================================================================
# Головна функція завдання
# ==========================================================================
def clean_and_rank(
    source: Any,
    top: int = 3,
    *,
    year_from: int | None = None,
    year_to: int | None = None,
    min_rating: float = 0.0,
    min_votes: int = 0,
    genres: Iterable[str] | None = None,
    skip_invalid: bool = False,
) -> list[Movie]:
    """Завантажити → нормалізувати → відфільтрувати → відсортувати → Top-N.

    ``source`` - будь-що, що приймає ``load_movies`` (JSON/CSV/str/Path/файл/список).
    ``skip_invalid=True`` - пропускати некоректні записи замість ValueError.
    """
    normalize_step = (
        compose(mapf(try_normalize), filt(lambda m: m is not None))
        if skip_invalid
        else mapf(normalize_movie)
    )
    result: list[Movie] = pipeline(
        source,
        load_movies,
        normalize_step,
        filt(
            build_filter(
                year_from=year_from,
                year_to=year_to,
                min_rating=min_rating,
                min_votes=min_votes,
                genres=genres,
            )
        ),
        rank_movies,
        top_n(top),
    )
    return result
