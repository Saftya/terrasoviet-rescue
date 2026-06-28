# TerraSoviet Data Rescue

## Project focus

This repository implements a reproducible pipeline for **TerraSoviet Data Rescue**.

Primary focus:

- **Track 1 — NLP and Document AI for historical geological reports**
  - OCR for scanned Soviet geological PDF reports.
  - Extraction of geological entities from OCR text.
  - Structured JSON output for geological sites.

Additional implemented bridge:

- **Track 3 — Coordinate extraction and WGS84 export**
  - Coordinate extraction from the coordinate catalog included in the Track 1 dataset.
  - Soft validation and filtering of OCR artifacts.
  - Export of valid coordinate points to WGS84 GeoJSON.

This project does **not** claim full Track 2 map vectorization. The produced GeoJSON contains extracted coordinate points, not vectorized geological map layers.

---

## What is implemented

### Track 1: OCR and structured extraction

The Track 1 pipeline processes scanned geological reports and creates structured machine-readable output.

Current flow:

```text
PDF reports
  → page images
  → OCR with Deepseek OCR
  → combined OCR text
  → semantic extraction with qwen3-6
  → structured geological sites JSON
```

Main Track 1 output:

```text
data/processed/sites.json
```

Intermediate OCR output:

```text
data/interim/reports_text.txt
```

The `sites.json` file contains extracted geological site records with fields such as:

```json
{
  "name": "Толагай",
  "ore_node": "Толагайский рудный узел",
  "gold_content": {
    "min_gt": 0.01,
    "max_gt": 23.9,
    "avg_gt": 10.0
  },
  "vein_thickness_m": [0.4, 1.2],
  "extent_m": 275.0,
  "forecast_reserves_kg": 540.0,
  "associated_minerals": [],
  "assessment": "перспективный",
  "coordinates": null,
  "source_doc": null
}
```

If the extraction LLM is unavailable, the pipeline falls back to rule-based extraction and still writes structured JSON instead of failing.

---

### Track 3 bridge: coordinate extraction and GeoJSON export

The coordinate stage extracts coordinate points from the coordinate catalog, validates them, and exports modern WGS84 geospatial files.

Current coordinate processing result on the demo dataset:

```text
raw = 64
valid = 63
named = 40
rejected = 1
```

Coordinate outputs:

```text
data/processed/coordinates.json
data/processed/coordinates_valid.json
data/processed/coordinates_named.json
data/processed/rejected_coordinates.json
data/processed/coordinates_wgs84.geojson
```

The coordinate pipeline keeps raw data, filters obvious OCR artifacts, and writes rejected points separately for quality control.

Example rejected coordinate:

```json
{
  "name": "за",
  "lat": 20.1660038031062,
  "lon": 20.21551051513928,
  "reject_reason": "outside_kazakhstan_bounds_or_invalid_coordinates"
}
```

The GeoJSON output uses the correct GeoJSON coordinate order:

```text
[longitude, latitude]
```

The CRS transformation is configured as:

```text
SOURCE_CRS=EPSG:4284
TARGET_CRS=EPSG:4326
```

---

## Repository structure

```text
.
├── config/
│   └── config.yaml
├── scripts/
│   └── run_pipeline.py
├── src/
│   ├── clients/
│   │   ├── llm_client.py
│   │   ├── ocr_client.py
│   │   ├── paddle_ocr_client.py
│   │   └── storage.py
│   ├── extract/
│   │   ├── coordinates.py
│   │   ├── entities.py
│   │   └── schema.py
│   ├── ingest/
│   │   ├── pdf_to_images.py
│   │   ├── image_loader.py
│   │   └── manifest.py
│   ├── config.py
│   └── pipeline.py
├── examples/
├── docs/
├── .env.example
├── requirements.txt
└── README.md
```

Runtime-generated files are written under:

```text
data/interim/
data/processed/
outputs/
```

These directories are ignored by Git.

---

## Setup/ Запуск команд

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a local environment file:

```bash
cp .env.example .env
```

Fill in `.env` with OCR and extraction credentials.

Do not commit `.env`.

---

## Environment variables

Example configuration:

```env
ALEM_BASE_URL=https://llm.alem.ai/v1
ALEM_API_KEY=<deepseek-ocr-api-key>
ALEM_MODEL=deepseek-ocr

EXTRACT_BASE_URL=https://llm.alem.ai/v1
EXTRACT_API_KEY=<qwen-api-key>
EXTRACT_MODEL=qwen3-6

MINIO_ENDPOINT=<s3-endpoint>
MINIO_ACCESS_KEY=<s3-access-key>
MINIO_SECRET_KEY=<s3-secret-key>
MINIO_BUCKET=<bucket-name>
MINIO_SECURE=true
MINIO_REGION=us-east-1

OCR_BACKEND=deepseek
OCR_LANG=rus+eng

SOURCE_CRS=EPSG:4284
TARGET_CRS=EPSG:4326
```

OCR and extraction use separate credentials because the OCR key may only have access to the OCR model, while semantic extraction uses a chat model such as `qwen3-6`.

---

## How to run

### Place input data first

The pipeline reads inputs from these folders. **If a folder is empty, the matching stage runs but produces no output.**

```text
data/raw/reports/     # scanned report PDFs   -> stage: extract
data/raw/catalogs/    # coordinate catalog PDFs -> stage: coords
data/raw/maps/        # map tiles               -> stage: maps
data/raw/reference/   # legend images + map_index.csv -> stage: legend
```

Verify the reports are visible (list must be non-empty):

```bash
python -c "from src.config import Config; print(list(Config().path('reports').glob('*.pdf')))"
```

### Check that the code compiles

```bash
python -m compileall src scripts
```

### Show CLI help

```bash
python scripts/run_pipeline.py --help
```

### Run Track 1 OCR

```bash
python scripts/run_pipeline.py --stage ocr --max-pages 50
```

Output:

```text
data/interim/reports_text.txt
```

> `ocr` produces text only, not JSON. To get `sites.json`, run the `extract` stage below.

### Run Track 1 extraction

```bash
python scripts/run_pipeline.py --stage extract --max-pages 50
```

Output:

```text
data/processed/sites.json          # or extracted_entities.json on LLM fallback
```

### Run Track 3 coordinate bridge

```bash
python scripts/run_pipeline.py --stage coords --max-pages 50
```

Outputs:

```text
data/processed/coordinates.json
data/processed/coordinates_valid.json
data/processed/coordinates_named.json
data/processed/rejected_coordinates.json
data/processed/coordinates_wgs84.geojson
```

### Run the full pipeline

```bash
python scripts/run_pipeline.py --stage all --max-pages 50
```

---

## Current demo outputs

On the current demo subset, the pipeline produces:

### Track 1

```text
data/interim/reports_text.txt
data/processed/sites.json
```

`sites.json` contains 3 extracted geological site records from the processed pages.

### Track 3 bridge

```text
data/processed/coordinates_wgs84.geojson
data/processed/coordinates_valid.json
data/processed/rejected_coordinates.json
```

Coordinate post-processing result:

```text
raw=64 valid=63 named=40 rejected=1
```

---

## Reproducibility

The project is designed to be run from the repository root using CLI stages.

No local absolute paths should be hardcoded.

The `--max-pages` option is provided for safe and fast demo runs on large scanned PDFs:

```bash
python scripts/run_pipeline.py --stage ocr --max-pages 50
python scripts/run_pipeline.py --stage coords --max-pages 50
```

For larger runs, increase or remove the page limit.

---

## Security

The following files and directories must not be committed:

```text
.env
.venv/
data/raw/
data/interim/
data/processed/
outputs/
docs/*.zip
```

Secrets and API keys should only be stored in `.env`.
