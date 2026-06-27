"""Загрузка изображений из папки (включая вложенные) — для плиток карт."""
from __future__ import annotations

from pathlib import Path

_EXT = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def load_images(folder: str | Path) -> list[Path]:
    folder = Path(folder)
    return sorted(p for p in folder.rglob("*") if p.suffix.lower() in _EXT)
