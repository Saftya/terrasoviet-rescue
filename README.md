# TerraSoviet Data Rescue

TerraSoviet Data Rescue is a minimal hackathon submission for a Track 1 + Track 3 bridge. It processes Soviet geological scanned PDFs, extracts structured site information, and converts coordinate catalogs from Pulkovo 1942 (EPSG:4284) to WGS84 (EPSG:4326).

## Problem
Soviet geological reports are often available only as scanned PDFs, and coordinate catalogs may use legacy Soviet datums. This makes the data hard to search, compare, and georeference at scale.

## Solution
The repository provides a lightweight, reproducible pipeline that:
- OCRs scanned geological documents,
- extracts structured geological site records as JSON,
- parses coordinate catalog text and transforms it to WGS84,
- writes reproducible outputs that can be reviewed and reused.

## Implemented Tracks
- Track 1: OCR and structured extraction from Soviet geological scanned PDFs.
- Track 3: coordinate extraction and transformation from Pulkovo 1942 EPSG:4284 to WGS84 EPSG:4326.
- Track 2 is not claimed as a full map-vectorization solution. The repository only includes OCR-based map-label support and should not be presented as full GeoJSON/Shapefile vectorization unless that functionality is added later.

## Architecture
- Configuration and paths are stored in [config/config.yaml](config/config.yaml).
- The entry point is [scripts/run_pipeline.py](scripts/run_pipeline.py).
- OCR and LLM calls are handled in [src/clients](src/clients).
- Extraction logic lives in [src/extract](src/extract).
- The pipeline orchestration is in [src/pipeline.py](src/pipeline.py).

## Installation
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Environment Variables
The repository expects the following environment variables:
- ALEM_BASE_URL
- ALEM_API_KEY
- ALEM_MODEL
- MINIO_ENDPOINT
- MINIO_ACCESS_KEY
- MINIO_SECRET_KEY
- MINIO_BUCKET
- OCR_LANG
- SOURCE_CRS
- TARGET_CRS

## Usage
```bash
python scripts/run_pipeline.py --help
python scripts/run_pipeline.py --stage all
```
Supported stages:
- ocr
- extract
- legend
- maps
- coords
- all

## Outputs
The pipeline writes JSON outputs to [data/processed](data/processed) when the relevant inputs are present:
- sites.json
- map_labels.json
- glossary.json
- coordinates.json

Example files are included in [examples](examples).

## Limitations
- This submission is intentionally lightweight and focuses on reproducibility and a clear bridge between OCR extraction and coordinate transformation.
- It depends on external OCR/LLM services and MinIO for image hosting.
- Full Track 2 map vectorization to GeoJSON/Shapefile is not implemented here.

## Reproducibility Notes
- The project uses repo-relative paths from [config/config.yaml](config/config.yaml).
- The environment contract is documented in [.env.example](.env.example).
- Sample outputs are provided in [examples](examples) to make the expected structure easier to inspect.
