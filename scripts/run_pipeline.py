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

from src.pipeline import Pipeline  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="TerraSoviet Track 1 pipeline")
    ap.add_argument(
        "--stage",
        default="all",
        choices=["ocr", "extract", "legend", "maps", "coords", "all"],
    )
    args = ap.parse_args()
    Pipeline().run(args.stage)


if __name__ == "__main__":
    main()
