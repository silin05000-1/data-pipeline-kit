# Data Pipeline Kit

ETL-инструмент на Python для очистки, дедупликации и объединения прайс-листов XLSX/CSV.  
Проект показывает практическую работу с данными: загрузка файлов, нормализация, валидация, дедупликация, объединение и экспорт результата.

**Публичный репозиторий:** https://github.com/silin05000-1/data-pipeline-kit

## Возможности

- **Загрузка прайс-листов:** XLSX/XLSM/CSV, несколько файлов или папка.
- **Нормализация данных:** приведение названий колонок, trim строк, удаление пустых строк.
- **Очистка типов:** приведение `price`/`quantity` к числовым значениям (пробелы, запятые, `₽`-форматы).
- **Валидация:** проверка обязательных колонок и пустых обязательных значений.
- **Дедупликация:** удаление дублей по ключу (по умолчанию `sku`, сохраняется последняя запись).
- **Объединение:** merge нескольких прайс-листов в единый результат.
- **Экспорт:** сохранение в XLSX или CSV.
- **CLI:** запуск одной командой, JSON-сводка для автоматизации.

## Стек

- Python 3.10+
- Pandas
- OpenPyXL
- Pytest

## Быстрый старт

```bash
git clone https://github.com/silin05000-1/data-pipeline-kit.git
cd data-pipeline-kit

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

### Демо на примерах из репозитория

```bash
data-pipeline-kit \
  --input examples/input/vendor_a.xlsx examples/input/vendor_b.xlsx \
  --output examples/output/merged_prices.xlsx \
  --json
```

Пример результата:

```json
{
  "input_files": 2,
  "rows_in": 7,
  "rows_out": 5,
  "duplicates_removed": 2,
  "output": "examples/output/merged_prices.xlsx",
  "columns": ["sku", "name", "price", "quantity", "category", "source_file"]
}
```

## CLI

```bash
data-pipeline-kit --input <files|dirs|globs> --output <result.xlsx|csv> [options]
```

| Опция | Описание | По умолчанию |
|---|---|---|
| `--input`, `-i` | Входные файлы/папки/glob-шаблоны | обязательно |
| `--output`, `-o` | Выходной файл `.xlsx` или `.csv` | обязательно |
| `--dedupe-by` | Колонки дедупликации через запятую, или `none` | `sku` |
| `--required` | Обязательные колонки через запятую, или `none` | `sku,name,price` |
| `--numeric` | Числовые колонки для приведения типов | `price,quantity` |
| `--keep` | Какой дубль оставлять: `first`/`last` | `last` |
| `--no-source-column` | Не добавлять колонку `source_file` | выключено |
| `--json` | Вывести сводку в JSON | выключено |

## Как устроен пайплайн

1. **Load** — чтение XLSX/CSV через Pandas/OpenPyXL.
2. **Merge** — объединение входных прайс-листов в единый набор.
3. **Clean** — нормализация колонок, trim, удаление пустых строк, приведение типов.
4. **Validate** — проверка обязательных полей.
5. **Deduplicate** — удаление дублей по бизнес-ключу.
6. **Export** — сохранение очищенного результата.

## Тесты

Бизнес-логика покрыта 12 автоматическими тестами на Pytest.

```bash
pytest
```

Покрываемые сценарии: нормализация колонок, очистка строк, приведение типов, дедупликация, валидация, merge, end-to-end пайплайн и CLI.

## Структура проекта

```text
.
├── examples/
│   ├── input/                # Демо-прайс-листы XLSX
│   └── output/               # Результат обработки
├── src/data_pipeline_kit/
│   ├── cli.py                # CLI
│   ├── cleaning.py           # Очистка, дедупликация, валидация
│   ├── errors.py             # Ошибки пайплайна
│   ├── loaders.py            # Загрузка XLSX/CSV
│   └── pipeline.py           # Merge + ETL-оркестрация
├── tests/                    # 12 тестов Pytest
├── pyproject.toml
└── README.md
```

## Для работодателей

Репозиторий открыт для просмотра: код, тесты и примеры запуска доступны публично.  
Если нужно быстро проверить проект: установите зависимости, запустите `pytest` и демо-команду из раздела «Быстрый старт».

## Лицензия

MIT — см. [LICENSE](LICENSE).
