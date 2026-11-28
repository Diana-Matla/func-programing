from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, NoReturn, Protocol, TypeAlias


@dataclass(frozen=True)
class JNull:
    pass


@dataclass(frozen=True)
class JBool:
    value: bool


@dataclass(frozen=True)
class JNumber:
    value: int | float

    def __post_init__(self) -> None:
        if isinstance(self.value, bool):
            raise TypeError("JNumber не приймає bool, використайте JBool")


@dataclass(frozen=True)
class JString:
    value: str


@dataclass(frozen=True)
class JArray:
    items: tuple[JSON, ...] = ()


@dataclass(frozen=True)
class JObject:
    fields: tuple[tuple[str, JSON], ...] = ()

    def __post_init__(self) -> None:
        keys = [k for k, _ in self.fields]
        if len(keys) != len(set(keys)):
            raise ValueError(f"дубльовані ключі в JObject: {keys}")


JSON: TypeAlias = JNull | JBool | JNumber | JString | JArray | JObject

JsonKind: TypeAlias = Literal["null", "bool", "number", "string", "array", "object"]

ALL_KINDS: tuple[JsonKind, ...] = (
    "null",
    "bool",
    "number",
    "string",
    "array",
    "object",
)


class Renderable(Protocol):
    def render(self) -> str: ...


def assert_never(value: NoReturn) -> NoReturn:
    raise AssertionError(f"необроблений вузол: {value!r}")
