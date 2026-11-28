from __future__ import annotations

import json
import math
from dataclasses import dataclass

from model import (
    JSON,
    JArray,
    JBool,
    JNull,
    JNumber,
    JObject,
    JString,
    Renderable,
    assert_never,
)


def _render_number(value: float) -> str:
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        raise ValueError(f"число {value} не можна представити в JSON")
    return repr(value)


def _render_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def render(node: JSON) -> str:
    match node:
        case JNull():
            return "null"
        case JBool(value=b):
            return "true" if b else "false"
        case JNumber(value=n):
            return _render_number(n)
        case JString(value=s):
            return _render_string(s)
        case JArray(items=items):
            return "[" + ", ".join(render(i) for i in items) + "]"
        case JObject(fields=fields):
            inner = ", ".join(f"{_render_string(k)}: {render(v)}" for k, v in fields)
            return "{" + inner + "}"
        case _:
            assert_never(node)


def render_pretty(node: JSON, indent: int = 2, level: int = 0) -> str:
    pad = " " * (indent * (level + 1))
    end_pad = " " * (indent * level)
    match node:
        case JArray(items=()):
            return "[]"
        case JObject(fields=()):
            return "{}"
        case JArray(items=items):
            lines = [pad + render_pretty(i, indent, level + 1) for i in items]
            return "[\n" + ",\n".join(lines) + "\n" + end_pad + "]"
        case JObject(fields=fields):
            lines = [
                f"{pad}{_render_string(k)}: {render_pretty(v, indent, level + 1)}"
                for k, v in fields
            ]
            return "{\n" + ",\n".join(lines) + "\n" + end_pad + "}"
        case JNull() | JBool() | JNumber() | JString():
            return render(node)
        case _:
            assert_never(node)


@dataclass(frozen=True)
class JsonDocument:
    root: JSON
    indent: int = 2

    def render(self) -> str:
        return render_pretty(self.root, self.indent)


def show(obj: Renderable) -> str:
    return obj.render()