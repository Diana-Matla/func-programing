from __future__ import annotations

import json
import sys

from evaluator import count_by_kind, count_nodes, depth, from_python, get_path, kind_of
from model import JSON, JArray, JBool, JNull, JNumber, JObject, JString
from pretty import JsonDocument, render, show


def build_demo() -> JSON:
    return JObject(
        (
            ("name", JString("Lab 08")),
            ("version", JNumber(1.0)),
            ("done", JBool(True)),
            ("mentor", JNull()),
            ("tags", JArray((JString("adt"), JString("match"), JString("mypy")))),
            (
                "students",
                JArray(
                    (
                        JObject((("name", JString("Олена")), ("grade", JNumber(95)))),
                        JObject((("name", JString("Іван")), ("grade", JNumber(88)))),
                    )
                ),
            ),
        )
    )


def report(doc: JSON) -> None:
    print("Компактний рендер:")
    print(render(doc))
    print()
    print("Pretty-print (через Protocol Renderable):")
    print(show(JsonDocument(doc)))
    print()
    print(f"Тип кореня:       {kind_of(doc)}")
    print(f"Кількість вузлів: {count_nodes(doc)}")
    print(f"Глибина дерева:   {depth(doc)}")
    print("Статистика за типами:")
    for kind, n in count_by_kind(doc).items():
        print(f"  {kind:<7} {n}")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv

    if args:
        try:
            with open(args[0], encoding="utf-8") as f:
                doc = from_python(json.load(f))
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            print(f"Помилка: {exc}", file=sys.stderr)
            return 1
        report(doc)
        return 0

    doc = build_demo()
    report(doc)

    print()
    found = get_path(doc, "students", 1, "name")
    print(f'get_path(doc, "students", 1, "name") -> {render(found) if found else None}')
    return 0


if __name__ == "__main__":
    sys.exit(main())
