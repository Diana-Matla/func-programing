"""Поліморфне завантаження фільмів через @singledispatch (ЛР 7, варіант 9).

``load_movies(src)`` приймає:
    * ``str``  - JSON-текст, CSV-текст або шлях до .json/.csv файлу;
    * ``Path`` - шлях до .json/.csv файлу;
    * відкритий текстовий файл (``io.TextIOBase``: результат ``open()``, ``StringIO``);
    * ``list``/``tuple`` - готова колекція словників або об'єктів ``Movie``.

Завжди повертає НОВИЙ ``list[dict[str, Any]]`` із "сирими" записами (вхідні дані
не змінюються). Нормалізація типів - окремий етап конвеєра в ``core.py``.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Callable
from functools import partial, singledispatch
from pathlib import Path
from typing import IO, Any

from models import Movie

RawMovie = dict[str, Any]

# "готова" функція відкриття з потрібним кодуванням (partial з методички)
open_text: Callable[[Path], IO[str]] = partial(open, encoding="utf-8", newline="")

SUPPORTED_SUFFIXES = (".json", ".csv")


# --------------------------------------------------------------------------
# Парсери тексту
# --------------------------------------------------------------------------
def _ensure_records(data: Any) -> list[RawMovie]:
    """JSON має бути списком об'єктів або {"movies": [...]}."""
    if isinstance(data, dict) and "movies" in data:
        data = data["movies"]
    if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
        raise ValueError("Очікується список об'єктів (list of dicts)")
    return [dict(r) for r in data]


def parse_json(text: str) -> list[RawMovie]:
    return _ensure_records(json.loads(text))


def parse_csv(text: str) -> list[RawMovie]:
    reader = csv.DictReader(io.StringIO(text), skipinitialspace=True)
    return [{k.strip(): v for k, v in row.items() if k is not None} for row in reader]


def parse_text(text: str) -> list[RawMovie]:
    """JSON, якщо текст починається з '[' або '{', інакше - CSV."""
    stripped = text.lstrip()
    if not stripped:
        return []
    return parse_json(stripped) if stripped[0] in "[{" else parse_csv(text)


# --------------------------------------------------------------------------
# singledispatch
# --------------------------------------------------------------------------
@singledispatch
def load_movies(src: object) -> list[RawMovie]:
    """Повертає список сирих записів про фільми з довільного джерела."""
    raise TypeError(f"Unsupported type: {type(src)!r}")


@load_movies.register
def _load_from_str(src: str) -> list[RawMovie]:
    stripped = src.strip()
    if not stripped:
        return []
    if stripped[0] in "[{" or "\n" in stripped:  # JSON- або CSV-текст
        return parse_text(stripped)
    return load_movies(Path(stripped))  # інакше це шлях


@load_movies.register
def _load_from_path(src: Path) -> list[RawMovie]:
    suffix = src.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(f"Непідтримуване розширення {suffix!r}: {SUPPORTED_SUFFIXES}")
    with open_text(src) as f:
        text = f.read()
    return parse_json(text) if suffix == ".json" else parse_csv(text)


@load_movies.register
def _load_from_file(src: io.TextIOBase) -> list[RawMovie]:
    return parse_text(src.read())


@load_movies.register(list)
@load_movies.register(tuple)
def _load_from_collection(src: list[Any] | tuple[Any, ...]) -> list[RawMovie]:
    if all(isinstance(r, Movie) for r in src):
        return [m.as_dict() for m in src]
    if not all(isinstance(r, dict) for r in src):
        raise ValueError("Очікується колекція словників або Movie")
    return [dict(r) for r in src]  # копії - без мутації вхідних даних
