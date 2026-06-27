"""Мост к Track 3: разбор каталога координат и перевод Пулково-1942 -> WGS84.

Внимание (из гайда хакатона): старые советские координаты — это датум
Пулково 1942 (EPSG:4284), а не WGS84. Без корректной трансформации возникают
сдвиги > 100 м. Для максимальной точности может потребоваться конкретный
pipeline трансформации / grid-файлы; базовый вариант через pyproj ниже.
"""
from __future__ import annotations

import re
from typing import Any

try:
    from pyproj import Transformer
except ImportError:  # pragma: no cover - depends on environment availability
    Transformer = None

# EPSG:4284 (Пулково 1942) -> EPSG:4326 (WGS84). always_xy -> порядок (lon, lat).
_T = Transformer.from_crs("EPSG:4284", "EPSG:4326", always_xy=True) if Transformer else None


def dms_to_decimal(deg: float, minute: float = 0.0, second: float = 0.0) -> float:
    return deg + minute / 60.0 + second / 3600.0


def pulkovo_to_wgs84(lat_dd: float, lon_dd: float) -> tuple[float, float]:
    if _T is None:
        return lat_dd, lon_dd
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


def _normalize_name(name: str | None) -> str:
    if not name:
        return ""
    value = name.strip()
    if value.startswith("I."):
        return "1." + value[2:]
    if value.startswith("I") and len(value) > 1 and value[1].isdigit():
        return "1" + value[1:]
    return value


def postprocess_coordinates(raw_points: list[dict]) -> dict[str, Any]:
    """Soft-filter coordinates, inherit empty names from the previous non-empty name, and export GeoJSON."""
    valid_points: list[dict] = []
    rejected_points: list[dict] = []
    last_non_empty_name = ""

    for point in raw_points:
        name = _normalize_name(point.get("name"))
        lat = point.get("lat")
        lon = point.get("lon")

        if lat is None or lon is None or not (40 <= lat <= 56 and 46 <= lon <= 88):
            rejected_points.append(
                {
                    "name": name,
                    "lat": lat,
                    "lon": lon,
                    "reject_reason": "outside_valid_bbox",
                }
            )
            continue

        if name:
            last_non_empty_name = name
            name_quality = "original_or_normalized"
            point_role = "named_point"
        else:
            name = last_non_empty_name
            name_quality = "inherited_from_previous"
            point_role = "continuation_point"

        valid_points.append(
            {
                "name": name,
                "lat": lat,
                "lon": lon,
                "name_quality": name_quality,
                "point_role": point_role,
                "source_datum": "Pulkovo-1942",
            }
        )

    named_points = [p for p in valid_points if p.get("name_quality") == "original_or_normalized"]
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [p["lon"], p["lat"]]},
                "properties": {
                    "name": p.get("name", ""),
                    "point_role": p.get("point_role", "named_point"),
                    "name_quality": p.get("name_quality", "original_or_normalized"),
                },
            }
            for p in valid_points
        ],
    }

    return {
        "raw": raw_points,
        "valid": valid_points,
        "named": named_points,
        "rejected": rejected_points,
        "geojson": geojson,
        "counts": {
            "raw": len(raw_points),
            "valid": len(valid_points),
            "named": len(named_points),
            "rejected": len(rejected_points),
        },
    }
