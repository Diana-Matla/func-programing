# Лабораторна робота №8 — Варіант 9: JSON-подібне дерево

Алгебраїчний тип даних (ADT) для JSON-дерева «по-Python'івськи»: незмінні
`dataclass`-вузли, `Union`/`TypeAlias`, `Literal`, `Protocol`, структурний
pattern matching `match/case`, чисті функції, `pytest` і `mypy --strict`.

## Модель

```
JSON = JNull | JBool | JNumber | JString | JArray | JObject
```

| Вузол     | Поля                                   |
|-----------|----------------------------------------|
| `JNull`   | —                                      |
| `JBool`   | `value: bool`                          |
| `JNumber` | `value: int \| float` (bool заборонено) |
| `JString` | `value: str`                           |
| `JArray`  | `items: tuple[JSON, ...]`              |
| `JObject` | `fields: tuple[tuple[str, JSON], ...]` (ключі унікальні) |

* Усі вузли — `@dataclass(frozen=True)`; колекції зберігаються як кортежі,
  тому дерево повністю незмінне.
* `JSON` — **рекурсивний TypeAlias** (`JArray`/`JObject` містять `JSON`).
* `JsonKind = Literal["null", "bool", "number", "string", "array", "object"]` —
  обмежений набір назв типів.
* `Renderable` — `Protocol` з методом `render() -> str`; його структурно
  задовольняє `JsonDocument`, а функція `show(obj: Renderable)` приймає будь-який
  такий об'єкт.
* `assert_never` у гілці `case _` гарантує вичерпність `match`: якщо додати
  новий вузол і забути `case`, mypy видасть помилку.

## Структура

```
lab08/
  model.py       # ADT та TypeAlias/Literal/Protocol
  evaluator.py   # чисті функції з match/case
  pretty.py      # текстове представлення
  main.py        # точка входу, демонстраційний запуск
  tests/         # pytest-тести
  mypy.ini
  pyproject.toml
  README.md
```

## Операції

| Функція | Файл | Опис |
|---|---|---|
| `render(node)` | pretty.py | компактний JSON в один рядок |
| `render_pretty(node, indent=2)` | pretty.py | багаторядковий рендер з відступами |
| `show(obj: Renderable)` | pretty.py | рендер будь-якого об'єкта за Protocol |
| `count_nodes(node)` | evaluator.py | кількість вузлів дерева |
| `count_by_kind(node)` | evaluator.py | статистика вузлів за `JsonKind` |
| `depth(node)` | evaluator.py | глибина дерева |
| `kind_of(node)` | evaluator.py | тип вузла як `Literal` |
| `from_python(value)` | evaluator.py | побудова дерева з результату `json.loads` |
| `get_path(node, *path)` | evaluator.py | доступ за шляхом, напр. `("users", 0, "name")` |

## Запуск

Вимоги: Python ≥ 3.10.

```bash
pip install mypy pytest

cd lab08
python main.py              # демо на вбудованому прикладі
python main.py data.json    # аналіз власного JSON-файлу
```

Приклад виводу (`python main.py`):

```
Компактний рендер:
{"name": "Lab 08", "version": 1.0, "done": true, "mentor": null, ...}
...
Тип кореня:       object
Кількість вузлів: 16
Глибина дерева:   4
```

## Тести

```bash
pytest -q
```

Тести покривають кожен варіант ADT, вкладені структури, глибоку вкладеність
(100 рівнів), екранування рядків, NaN, дубльовані ключі, `JNumber(True)`,
незмінність вузлів і те, що функції не змінюють вхідні дані.

## Перевірка типів

```bash
mypy --strict .
```

Або з батьківського каталогу:

```bash
mypy --strict lab08 --config-file lab08/mypy.ini
```

Очікуваний результат: `Success: no issues found`.

## Перевірте себе

1. **Чи забороняє mypy передати `str` замість `JSON`?** Так: `render("abc")` →
   `Argument 1 to "render" has incompatible type "str"`.
2. **Чи помітить mypy значення поза `Literal`?** Так: `x: JsonKind = "list"` →
   помилка типу.
3. **Що буде, якщо додати новий вузол і забути оновити функцію?** Завдяки
   `assert_never` mypy повідомить: `Argument 1 to "assert_never" has incompatible
   type "<НовийВузол>"; expected "Never"`.
