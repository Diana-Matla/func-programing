# ЛР 7. functools та operator — Варіант 9 «Фільми та рейтинги»

Функціональний конвеєр: сирі записи про фільми (`title, genre, year, rating, votes`)
→ нормалізація → фільтри за роком і мінімальним рейтингом (налаштовуються через
`partial`) → рейтинг → Top-N. Поліморфне завантаження `load_movies` через
`@singledispatch`, клас `Movie` з `@total_ordering` (rating → votes → title).

## Структура

```
lab07/
├── core.py           # pipeline, compose, mapf/filt, нормалізація, фільтри (partial),
│                     # сортування, агрегації (reduce), clean_and_rank
├── loaders.py        # load_movies (@singledispatch): str / Path / файл / list / tuple; JSON і CSV
├── models.py         # Movie і Box з @total_ordering
├── main.py           # точка входу: демо + самоперевірка "✅ Усі тести пройдено!"
├── tests/test_lab07.py
├── sample_data.json  # 15 фільмів з "брудним" форматуванням
├── sample_data.csv   # ті самі дані у CSV
├── pyproject.toml, mypy.ini, requirements.txt
```

## Швидкий старт

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

pytest -q
python main.py
```

## Запуск програми

```bash
python main.py                                          # Top-5 + усі демо + самоперевірка
python main.py --top 5 --year-from 2000 --min-rating 8.5
python main.py sample_data.csv --genre sci-fi --genre drama --top 3
python main.py --year-from 2014 --year-to 2014 --min-votes 1000000
python main.py --self-test                              # лише швидкі тести (assert)
```

| Параметр | Опис |
|---|---|
| `source` | JSON- або CSV-файл (за замовчуванням `sample_data.json`) |
| `--top` | розмір Top-N (за замовчуванням 5) |
| `--year-from`, `--year-to` | діапазон років (включно) |
| `--min-rating` | мінімальний рейтинг |
| `--min-votes` | мінімальна кількість голосів |
| `--genre` | жанр, можна кілька разів (регістр і пробіли не важливі) |

## Головна функція

```python
def clean_and_rank(source, top=3, *, year_from=None, year_to=None,
                   min_rating=0.0, min_votes=0, genres=None, skip_invalid=False):
    return pipeline(
        source,
        load_movies,                 # singledispatch: будь-яке джерело → list[dict]
        mapf(normalize_movie),       # partial(map, ...) → Movie
        filt(build_filter(...)),     # partial(filter, ...) з partial-фільтрами
        rank_movies,                 # partial(sorted, reverse=True) + total_ordering
        top_n(top),                  # islice
    )
```

## Де що з функціональних засобів

| Засіб | Використання |
|---|---|
| `reduce` | `pipeline`, `all_of` (об'єднання предикатів), `total_votes`, `weighted_rating`, `count_by_genre` (новий dict на кожному кроці, без мутації), `best_movie` |
| `partial` | `mapf`/`filt`, фільтри `year_between`/`rating_at_least`/`votes_at_least`/`genre_in`, `rank_movies`, `open_text = partial(open, encoding="utf-8", newline="")`, `remove_separators = partial(re.sub, ...)`, кроки сортування |
| `itemgetter` | поля сирого запису, `rank_records` (сортування словників за кількома ключами) |
| `attrgetter` | `rank_by_genre` (genre ↑, rating ↓, title ↑), агрегації |
| `methodcaller` | `strip`, `lower`, `split`, `replace`, `casefold` |
| `singledispatch` | `load_movies`: `str` (JSON-текст / CSV-текст / шлях), `Path` (.json/.csv), `io.TextIOBase` (відкритий файл, `StringIO`), `list`/`tuple` (словники або `Movie`) |
| `total_ordering` | `Movie` (rating → votes → title), `Box` (об'єм → площа фронту → w); у `__eq__`/`__lt__` — `NotImplemented` для чужих типів |

## На що звернути увагу

- **Порядок `Movie`.** «Більший» фільм — кращий: вищий рейтинг, далі більше голосів.
  Коли збігається і те, і те, кращим вважається фільм, чия назва раніше за абеткою.
  Тому `max(movies)` — найкращий, а `sorted(movies, reverse=True)` — готовий рейтинг
  (rating ↓, votes ↓, title ↑). `__eq__` порівнює той самий ключ, тож порядок
  узгоджений, а `__hash__` теж визначено.
- **Нормалізація** розуміє `"2 900 000"`, `"2,000,000"`, `"8,5"`, зайві пробіли й регістр.
  Для назв замість `str.title` використано `string.capwords`, бо `title()` псує
  апострофи (`"Schindler'S List"`).
- **Без мутації.** `Movie` — `frozen`, лоадери повертають копії вхідних словників,
  агрегації будують нові об'єкти.
- **Некоректні записи** → `ValueError` з поясненням; `skip_invalid=True` їх пропускає.
- **Крайні випадки:** порожнє джерело, `top=0`, `top<0` (`ValueError`), непідтримуваний
  тип (`TypeError`) чи розширення файлу (`ValueError`), JSON не у формі списку об'єктів.

## Перевірка якості

```bash
pytest -q        # 79 тестів
mypy .           # strict
black --check .
ruff check .
```
