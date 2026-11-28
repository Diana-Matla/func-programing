from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import total_ordering
from typing import Any


@total_ordering
@dataclass(frozen=True, eq=False)
class Movie:
    title: str
    genre: str
    year: int
    rating: float
    votes: int

    def _key(self) -> tuple[float, int, str]:
        return (self.rating, self.votes, self.title.casefold())

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Movie):
            return NotImplemented
        return self._key() == other._key()

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Movie):
            return NotImplemented
        mine, theirs = self._key(), other._key()
        if mine[:2] != theirs[:2]:
            return mine[:2] < theirs[:2]
        return mine[2] > theirs[2]

    def __hash__(self) -> int:
        return hash(self._key())

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)

    def __str__(self) -> str:
        votes = f"{self.votes:,}".replace(",", " ")
        head = f"{self.title} ({self.year}) [{self.genre}]"
        return f"{head} ★ {self.rating:.1f}, голосів: {votes}"


@total_ordering
@dataclass(frozen=True, eq=False)
class Box:
    w: float
    h: float
    d: float

    @property
    def volume(self) -> float:
        return self.w * self.h * self.d

    @property
    def front_area(self) -> float:
        return self.w * self.h

    def _key(self) -> tuple[float, float, float]:
        return (self.volume, self.front_area, self.w)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Box):
            return NotImplemented
        return self._key() == other._key()

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Box):
            return NotImplemented
        return self._key() < other._key()

    def __hash__(self) -> int:
        return hash(self._key())
