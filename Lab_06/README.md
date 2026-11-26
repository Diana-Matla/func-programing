# ЛР 6. Замикання та декоратори як HOF — Варіант 9 «Декоратор валідації аргументів»

Фабрика валідаторів-замикань + параметризований декоратор `@validate`, який
перевіряє діапазони й типові умови **до** виконання функції (і, за бажанням,
результат — після). Поруч — `@timed`, `@retries`, `@cached` з методички.

## Структура

```
lab06/
├── closures.py     # make_counter (nonlocal), make_logger, make_log_collector
│                   # + фабрика валідаторів: in_range, of_type, positive, non_empty,
│                   #   length_between, matches, one_of, predicate, all_of, optional
├── decorators.py   # validate, ValidationError, timed, retries, cached
├── main.py         # точка входу: демо + CLI для розрахунку ІМТ
├── tests/          # pytest, 86 тестів, без реального sleep/часу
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
python main.py                              # демо: коректні й некоректні дані
python main.py --weight 70 --height 1.75    # ІМТ = 22.9
python main.py --weight -5 --height 1.75    # помилка валідації, код виходу 1
```

## Як це працює

### Валідатор = замикання

Валідатор — будь-яка функція `Callable[[Any], str | None]`: `None` — значення
коректне, рядок — текст помилки. Фабрики захоплюють свої параметри в замиканні:

```python
def in_range(min_value=None, max_value=None, *, inclusive=True) -> Validator:
    ...                      # перевірка параметрів фабрики - одразу
    def check(value):        # min_value / max_value - вільні змінні
        ...
    return check
```

### `@validate` — фабрика декоратора

```python
@validate(
    {"username": all_of(of_type(str), length_between(3, 20)),
     "age": [of_type(int), in_range(14, 120)],   # список = по черзі
     "role": one_of("user", "admin")},
    result=None,          # валідатор результату (пост-умова)
    collect_all=True,     # зібрати помилки з усіх параметрів
    logger=log,           # ін'єкція логера
    on_error=hook,        # хук, отримує ValidationError
)
def register_user(username: str, age: int, role: str = "user") -> dict: ...
```

- аргументи зв'язуються через `inspect.signature(...).bind`, тож позиційні й
  іменовані виклики перевіряються однаково, а **значення за замовчуванням теж
  валідуються**;
- при помилці кидається `ValidationError` (підклас `ValueError`) зі списком
  `FieldError(param, value, message)`; сама функція **не викликається**;
- опечатка в імені параметра в `rules` → `ValueError` одразу під час декорування.

### Порядок декораторів

Застосовуються знизу вгору, виконуються зверху вниз. У `main.py`:

```python
@timed(...)       # зовні: час логується навіть для відхилених викликів (finally)
@validate(...)    # некоректні дані не потрапляють ні в кеш, ні в повтори
@cached(ttl=60)   # успішний результат кешується
@retries(...)     # повтори ConnectionError/TimeoutError всередині кешу
def exchange_rate(currency: str) -> float: ...
```

Різницю порядку підтверджують тести в `tests/test_composition.py`.

## Обов'язкові вимоги — де виконано

| Вимога | Де |
|---|---|
| ≥ 2 замикання, одне з `nonlocal` | `make_counter` (nonlocal), `make_logger`, `make_log_collector`, усі валідатори; хук `on_error` у `main.demo` |
| ≥ 3 параметризовані декоратори | `validate`, `timed`, `retries`, `cached` + їх композиція |
| `functools.wraps`, `ParamSpec`/`TypeVar` | усі декоратори в `decorators.py` |
| Ін'єкція залежностей | `clock`, `logger`, `sleep`, `rand`, `time_fn`, `on_error`, `rate_provider` |
| Без реального sleep у тестах | `sleep=fake`, `clock=fake`, `time_fn=fake` |
| `__name__`, `__doc__`, `__wrapped__` | `tests/test_metadata.py` |
| Тести: норма, винятки, межі, стан closure | `tests/` (86 тестів) |
| pytest, mypy, black, ruff | усе чисто |

## Перевірка якості

```bash
pytest -q
mypy .
black --check .
ruff check .
```
