# Завдання: ЛР 5, варіант 9 — «Циклічний розклад»

**Вхідний потік:** список змін/чергувань.

**Основне завдання:** побудувати нескінченний циклічний розклад та отримати план
на N днів; додати нумерацію.

**Обов'язкові інструменти:** `cycle`, `count`, `zip`, `islice`.

## Обов'язкові вимоги та де вони виконані

| Вимога | Реалізація |
|---|---|
| Власний генератор з `yield` / `yield from` | `fib_stream`, `naturals` (`streams.py`); `days_from`, `rotation` (`schedule.py`) |
| ≥ 3 засоби `itertools` | `cycle`, `count`, `islice`, `takewhile`, `dropwhile`, `accumulate`, `starmap` |
| Універсальні `take`, `drop`, `sliding_window` | `streams.py`, використані в `schedule.py` |
| Не матеріалізувати нескінченний потік | список створює лише фінальний `take` |
| Тест на лінивість | `tests/test_laziness.py` |
| Крайні випадки | порожнє джерело, `n=0`, `k > len`, `k <= 0`, від'ємні `n` — `tests/` |
| pytest-тести | 62 тести у `tests/` |
| Структура проєкту | `streams.py`, `schedule.py`, `main.py`, `tests/`, `README.md`, `requirements.txt`, `pyproject.toml`, `mypy.ini` |

## Оцінювання (10 балів)

- Коректність (4): правильні результати, крайні випадки враховані.
- Лінивість/пам'ять (3): немає зайвої матеріалізації; нескінченні стріми обмежені.
- Використання itertools (2): `islice`, `accumulate`, `takewhile`/`dropwhile`.
- Стиль/тестування (1): pytest, typing, black/ruff чисті.
