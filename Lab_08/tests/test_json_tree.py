from __future__ import annotations

import dataclasses
import math

import pytest

from evaluator import count_by_kind, count_nodes, depth, from_python, get_path, kind_of
from model import JSON, JArray, JBool, JNull, JNumber, JObject, JString
from pretty import JsonDocument, render, render_pretty, show


def nested() -> JSON:
    # {"a": [1, {"b": null}], "c": true}
    return JObject(
        (
            ("a", JArray((JNumber(1), JObject((("b", JNull()),))))),
            ("c", JBool(True)),
        )
    )


# ---------------- кожен варіант ADT ----------------


@pytest.mark.parametrize(
    ("node", "expected", "kind"),
    [
        (JNull(), "null", "null"),
        (JBool(True), "true", "bool"),
        (JBool(False), "false", "bool"),
        (JNumber(42), "42", "number"),
        (JNumber(-3.5), "-3.5", "number"),
        (JString("hi"), '"hi"', "string"),
        (JArray(), "[]", "array"),
        (JObject(), "{}", "object"),
    ],
)
def test_scalars_and_empty(node: JSON, expected: str, kind: str) -> None:
    assert render(node) == expected
    assert kind_of(node) == kind
    assert count_nodes(node) == 1
    assert depth(node) == 1


# ---------------- вкладені структури ----------------


def test_render_nested() -> None:
    assert render(nested()) == '{"a": [1, {"b": null}], "c": true}'


def test_count_nested() -> None:
    # object, array, 1, object, null, true
    assert count_nodes(nested()) == 6


def test_count_by_kind() -> None:
    assert count_by_kind(nested()) == {
        "null": 1,
        "bool": 1,
        "number": 1,
        "string": 0,
        "array": 1,
        "object": 2,
    }


def test_depth_nested() -> None:
    assert depth(nested()) == 4


def test_render_pretty() -> None:
    expected = (
        '{\n  "a": [\n    1,\n    {\n      "b": null\n    }\n  ],\n  "c": true\n}'
    )
    assert render_pretty(nested()) == expected


def test_protocol_renderable() -> None:
    doc = JsonDocument(JArray((JNumber(1),)), indent=4)
    assert show(doc) == "[\n    1\n]"


def test_get_path() -> None:
    assert get_path(nested(), "a", 1, "b") == JNull()
    assert get_path(nested(), "a", -2) == JNumber(1)
    assert get_path(nested(), "a", 5) is None
    assert get_path(nested(), "zzz") is None
    assert get_path(nested()) == nested()


# ---------------- from_python ----------------


def test_from_python_roundtrip() -> None:
    data = {"a": [1, {"b": None}], "c": True}
    assert from_python(data) == nested()


def test_from_python_bool_not_number() -> None:
    assert from_python(True) == JBool(True)
    assert from_python(0) == JNumber(0)


def test_from_python_bad_type() -> None:
    with pytest.raises(TypeError):
        from_python({1, 2})


def test_from_python_bad_key() -> None:
    with pytest.raises(TypeError):
        from_python({1: "x"})


# ---------------- граничні / помилкові випадки ----------------


def test_string_escaping() -> None:
    assert render(JString('a"b\nc')) == '"a\\"b\\nc"'
    assert render(JString("Київ")) == '"Київ"'


def test_nan_not_renderable() -> None:
    with pytest.raises(ValueError):
        render(JNumber(math.nan))


def test_jnumber_rejects_bool() -> None:
    with pytest.raises(TypeError):
        JNumber(True)


def test_duplicate_keys_rejected() -> None:
    with pytest.raises(ValueError):
        JObject((("k", JNull()), ("k", JNull())))


def test_nodes_are_immutable() -> None:
    node = JString("x")
    with pytest.raises(dataclasses.FrozenInstanceError):
        node.value = "y"  # type: ignore[misc]


def test_functions_do_not_mutate_input() -> None:
    doc = nested()
    before = render(doc)
    count_nodes(doc)
    count_by_kind(doc)
    render_pretty(doc)
    assert render(doc) == before
    assert doc == nested()


def test_deep_nesting() -> None:
    node: JSON = JNull()
    for _ in range(100):
        node = JArray((node,))
    assert depth(node) == 101
    assert count_nodes(node) == 101
