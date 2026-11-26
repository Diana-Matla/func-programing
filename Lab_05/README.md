# ЛР 5. Ліниві обчислення: генератори та itertools — Варіант 9 «Циклічний розклад»

Зі скінченного списку змін (наприклад `Ранок, День, Ніч, Вихідний`) будується
**нескінченний** лінивий розклад з нумерацією днів і датами. План на N днів
отримується обмеженням цього потоку через `islice`/`take`.

## Структура

```
lab5_variant9/
├── streams.py      # універсальні утиліти: fib_stream, naturals, take, drop,
│                   # sliding_window, moving_average, обгортки accumulate/takewhile/dropwhile
├── schedule.py     # варіант 9: cyclic_schedule, plan_for_days, plan_until, find_streak...
├── main.py         # точка входу (CLI), демо
├── tests/          # pytest: Фібоначчі, take/drop, вікна, accumulate, розклад, лінивість, main
├── ASSIGNMENT.md   # формулювання завдання та критерії
├── pyproject.toml  # black / ruff / pytest
├── mypy.ini        # mypy --strict
└── requirements.txt
```

## Швидкий старт

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

pytest -q
python main.py
```

## Запуск програми (main.py)

```bash
python main.py                                   # 10 днів від сьогодні
python main.py --shifts "Ранок,День,Ніч,Вихідний" --days 14 --start 2026-12-01
python main.py --days 7 --skip 7                 # другий тиждень (нумерація 8..14)
python main.py --until 2026-12-20                # розклад до дати (takewhile)
python main.py --window 3                        # шукати 3 однакові зміни поспіль
```

| Параметр   | Опис                                         | За замовчуванням                |
|------------|----------------------------------------------|---------------------------------|
| `--shifts` | зміни через кому                             | `Ранок,День,Ніч,Ніч,Вихідний`   |
| `--days`   | на скільки днів план                         | `10`                            |
| `--start`  | дата першого дня `РРРР-ММ-ДД`                | сьогодні                        |
| `--skip`   | пропустити перші N днів                      | `0`                             |
| `--until`  | показати розклад до дати включно             | —                               |
| `--window` | довжина серії однакових змін для пошуку      | `2`                             |

## Як це влаштовано

Серце варіанта — один рядок:

```python
starmap(DayPlan, zip(count(first_day), days_from(start), cycle(shifts)))
```

- `count` — нескінченна нумерація днів;
- `days_from` — власний генератор дат (`yield`);
- `cycle` — нескінченне повторення змін;
- `zip` склеює три нескінченні потоки, `starmap` пакує їх у `DayPlan`.

Далі розклад лише обмежується/перетворюється:

| Функція                 | Інструменти                     | Що робить                                   |
|-------------------------|---------------------------------|---------------------------------------------|
| `plan_for_days`         | `drop`, `take` (`islice`)       | план на N днів з пропуском перших `skip`    |
| `plan_until`            | `takewhile`                     | розклад до дати                             |
| `running_shift_count`   | `accumulate`                    | накопичена кількість певної зміни           |
| `consecutive_days`      | `sliding_window`                | вікна з k днів поспіль                      |
| `find_streak`           | `islice` + `sliding_window`     | перша серія з k однакових змін              |
| `rotation`              | `yield from`                    | навчальний аналог `cycle`                   |

## На що звернути увагу

- **Лінивість.** Створення розкладу нічого не обчислює; `take(5, ...)` бере рівно 5
  елементів. Це перевіряють тести `tests/test_laziness.py` через обгортку-лічильник
  `CountingIterator`. Навіть `skip=1_000_000` не створює великого списку — потік
  просто «прокручується».
- **Нескінченні потоки завжди обмежені**: `take`, `islice`, `takewhile` або
  параметр `horizon` у `find_streak` (без нього пошук неіснуючої серії не
  завершився б ніколи).
- **Генератор вичерпується.** Для кожного нового проходу в `main.py` створюється
  новий `cyclic_schedule(...)`.
- **Крайні випадки:** порожній список змін → порожній розклад; `n=0` → `[]`;
  від'ємні `n` → `ValueError`; `k` більше за довжину скінченного потоку → жодного
  вікна; `k <= 0` → `ValueError` одразу під час виклику `sliding_window`.

## Перевірка якості

```bash
pytest -q        # 62 тести
mypy .           # strict
black --check .
ruff check .
```
