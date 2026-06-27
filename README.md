# TerraSoviet Data Rescue — Track 1 (NLP & Document AI)

Конвейер для оцифровки советских геологических отчётов (архив №25834,
Агадырская ГПП, 1970–1973): **OCR → извлечение геологических сущностей →
структурированный JSON**, готовый к геопривязке (Track 3).

## Стек (Alem.ai, OpenAI-совместимый API — `https://llm.alem.ai/v1`)

| Этап | Модель | Endpoint |
|------|--------|----------|
| OCR выцветшей кириллицы | `deepseek-ocr` | `/v1/chat/completions` |
| Извлечение сущностей в JSON | `qwen3-6` | `/v1/chat/completions` |
| Матчинг названий участков (опц.) | `text-1024` | `/v1/embeddings` |
| Ранжирование для RAG/QA (опц.) | `reranker` | `/v1/rerank` |

> **MinIO обязателен:** Deepseek OCR принимает картинку только по публичному
> URL, поэтому каждый файл сначала грузится в MinIO, а в OCR уходит
> presigned-ссылка. Настройте `MINIO_*` в `.env`.

## Структура

```
terrasoviet-rescue/
├── config/config.yaml        # вся настройка, без хардкода
├── data/
│   ├── raw/{reports,catalogs,maps}/   # сюда кладём входные файлы
│   ├── interim/              # OCR-текст, промежуточное
│   └── processed/            # итоговые JSON
├── src/
│   ├── config.py             # загрузка YAML + .env
│   ├── clients/{ocr_client,llm_client}.py
│   ├── ingest/{pdf_to_images,image_loader}.py
│   ├── extract/{schema,entities,coordinates}.py
│   ├── utils/logging_conf.py
│   └── pipeline.py           # оркестратор
├── scripts/run_pipeline.py   # точка входа (CLI)
├── outputs/                  # логи, failed.log
├── requirements.txt
└── .env.example
```

## Установка

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # впишите ALEM_BASE_URL и ALEM_API_KEY
```

## Данные

Положите файлы по папкам: отчёты → `data/raw/reports/`, каталог координат →
`data/raw/catalogs/`, плитки карт (две папки по 50) → `data/raw/maps/<имя_карты>/`.

## Запуск

```bash
python scripts/run_pipeline.py --stage all
# или поэтапно: --stage ocr | extract | maps | coords
```

Результаты появятся в `data/processed/`: `sites.json`, `map_labels.json`,
`coordinates.json`.

## Под критерии жюри

- **Без хардкода** — все пути и модели в `config/config.yaml`.
- **Масштабируемость** — один вызов обрабатывает любую папку документов; ретраи
  на API через `tenacity`.
- **Устойчивость** — сбой на одном документе не роняет конвейер, ошибки идут в
  `outputs/failed.log`.
- **Воспроизводимость** — `requirements.txt` + `.env.example` + единый
  `run_pipeline.py`.
