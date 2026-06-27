"""CLI входная точка. Запуск из корня проекта:

    python scripts/run_pipeline.py --stage all

Этапы:
    ocr     — сканы отчётов -> текст
    extract — текст -> JSON участков
    maps    — плитки карт -> подписи
    coords  — каталог координат -> WGS84
    all     — всё по порядку
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main() -> None:
    ap = argparse.ArgumentParser(
        description="TerraSoviet Track 1 + Track 3 bridge pipeline"
    )
    ap.add_argument(
        "--stage",
        default="all",
        choices=["ocr", "extract", "legend", "maps", "coords", "all"],
        help="Pipeline stage to run",
    )
    ap.add_argument(
        "--max-pages",
        type=int,
        default=5,
        help="Maximum number of PDF pages to process per document. Use 0 or None to process all pages.",
    )
    args = ap.parse_args()

    if args.max_pages is not None and args.max_pages < 0:
        ap.error("--max-pages must be 0 or greater")

    try:
        from src.pipeline import Pipeline  # noqa: E402

        Pipeline(max_pages=args.max_pages).run(args.stage)
    except RuntimeError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
