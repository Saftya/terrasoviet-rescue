"""Мост к Track 3: разбор каталога координат и перевод Пулково-1942 -> WGS84.

Внимание (из гайда хакатона): старые советские координаты — это датум
Пулково 1942 (EPSG:4284), а не WGS84. Без корректной трансформации возникают
сдвиги > 100 м. Для максимальной точности может потребоваться конкретный
pipeline трансформации / grid-файлы; базовый вариант через pyproj ниже.
"""
from __future__ import annotations

import re

from pyproj import Transformer

# EPSG:4284 (Пулково 1942) -> EPSG:4326 (WGS84). always_xy -> порядок (lon, lat).
_T = Transformer.from_crs("EPSG:4284", "EPSG:4326", always_xy=True)


def dms_to_decimal(deg: float, minute: float = 0.0, second: float = 0.0) -> float:
    return deg + minute / 60.0 + second / 3600.0


def pulkovo_to_wgs84(lat_dd: float, lon_dd: float) -> tuple[float, float]:
    lon, lat = _T.transform(lon_dd, lat_dd)
    return lat, lon


# строка вида: "15 Толагай 48 16 73 40" (град-мин широты, град-мин долготы)
_LINE = re.compile(
    r"(?P<name>[А-ЯЁа-яё .\-IVX0-9]+?)\s+"
    r"(?P<lat_d>\d{2})\D{0,2}(?P<lat_m>\d{2})\D+"
    r"(?P<lon_d>\d{2})\D{0,2}(?P<lon_m>\d{2})"
)


def parse_catalog_text(text: str) -> list[dict]:
    """Грубый парсер OCR-текста каталога. Подстройте regex под реальный вывод OCR."""
    out: list[dict] = []
    for line in text.splitlines():
        m = _LINE.search(line)
        if not m:
            continue
        lat = dms_to_decimal(int(m["lat_d"]), int(m["lat_m"]))
        lon = dms_to_decimal(int(m["lon_d"]), int(m["lon_m"]))
        wlat, wlon = pulkovo_to_wgs84(lat, lon)
        out.append({"name": m["name"].strip(), "lat": wlat, "lon": wlon})
    return out
