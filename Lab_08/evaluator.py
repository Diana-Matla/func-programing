from __future__ import annotations

from model import (
    ALL_KINDS,
    JSON,
    JArray,
    JBool,
    JNull,
    JNumber,
    JObject,
    JsonKind,
    JString,
    assert_never,
)


def kind_of(node: JSON) -> JsonKind:
    match node:
        case JNull():
            return "null"
        case JBool():
            return "bool"
        case JNumber():
            return "number"
        case JString():
            return "string"
        case JArray():
            return "array"
        case JObject():
            return "object"
        case _:
            assert_never(node)


def count_nodes(node: JSON) -> int:
    match node:
        case JNull() | JBool() | JNumber() | JString():
            return 1
        case JArray(items=items):
            return 1 + sum(count_nodes(item) for item in items)
        case JObject(fields=fields):
            return 1 + sum(count_nodes(value) for _, value in fields)
        case _:
            assert_never(node)


def count_by_kind(node: JSON) -> dict[JsonKind, int]:
    stats: dict[JsonKind, int] = {kind: 0 for kind in ALL_KINDS}

    def walk(n: JSON) -> None:
        stats[kind_of(n)] += 1
        match n:
            case JArray(items=items):
                for item in items:
                    walk(item)
            case JObject(fields=fields):
                for _, value in fields:
                    walk(value)
            case _:
                pass

    walk(node)
    return stats


def depth(node: JSON) -> int:
    match node:
        case JNull() | JBool() | JNumber() | JString():
            return 1
        case JArray(items=items):
            return 1 + max((depth(i) for i in items), default=0)
        case JObject(fields=fields):
            return 1 + max((depth(v) for _, v in fields), default=0)
        case _:
            assert_never(node)


def from_python(value: object) -> JSON:
    match value:
        case None:
            return JNull()
        case bool(b):
            return JBool(b)
        case int(i):
            return JNumber(i)
        case float(f):
            return JNumber(f)
        case str(s):
            return JString(s)
        case list(xs) | tuple(xs):
            return JArray(tuple(from_python(x) for x in xs))
        case dict(d):
            pairs: list[tuple[str, JSON]] = []
            for k, v in d.items():
                if not isinstance(k, str):
                    raise TypeError(f"ключ JSON-об'єкта має бути str, отримано {k!r}")
                pairs.append((k, from_python(v)))
            return JObject(tuple(pairs))
        case _:
            raise TypeError(f"непідтримуваний тип для JSON: {type(value).__name__}")


def get_path(node: JSON, *path: str | int) -> JSON | None:
    if not path:
        return node
    head, *rest = path
    match node, head:
        case JArray(items=items), int(i) if -len(items) <= i < len(items):
            return get_path(items[i], *rest)
        case JObject(fields=fields), str(key):
            for k, v in fields:
                if k == key:
                    return get_path(v, *rest)
            return None
        case _:
            return None
