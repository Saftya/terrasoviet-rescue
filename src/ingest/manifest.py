"""Перечень названий карт: связывает тайл (папка + файл) с именем карты.

CSV-формат (колонки): folder,file,map_name
    file = '*' означает «вся папка» (одно имя на все тайлы внутри).
Если перечня нет — возвращаем пустой индекс, и тайлы остаются без имён.
"""
from __future__ import annotations

import csv
from pathlib import Path


def load_map_index(path: str | Path) -> dict[tuple[str, str], str]:
    path = Path(path)
    if not path.exists():
        return {}
    index: dict[tuple[str, str], str] = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            folder = (row.get("folder") or "").strip()
            file = (row.get("file") or "").strip()
            name = (row.get("map_name") or "").strip()
            if folder and name:
                index[(folder, file)] = name
    return index


def lookup_name(index: dict[tuple[str, str], str], folder: str, file: str) -> str:
    """Сначала точное совпадение (folder, file), затем правило (folder, '*')."""
    return index.get((folder, file)) or index.get((folder, "*")) or ""
