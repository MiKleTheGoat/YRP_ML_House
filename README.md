# YRP ML House

Сервис сбора, анализа и интеллектуального поиска недвижимости в Москве.

## Установка для разработки

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

После editable-установки пакет `yrp_ml_house` доступен из CLI, pytest,
FastAPI и Celery без ручной настройки `PYTHONPATH`.

