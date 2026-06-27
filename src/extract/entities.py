"""Извлечение сущностей из OCR-текста через LLM + валидация схемой."""
from __future__ import annotations

import re
from typing import Any

try:
    from pydantic import ValidationError
except ImportError:  # pragma: no cover - depends on environment availability
    ValidationError = ValueError

from ..clients.llm_client import LLMClient

try:
    from .schema import Site
except ImportError:  # pragma: no cover - depends on environment availability
    class Site(dict):
        def model_dump(self) -> dict[str, Any]:
            return dict(self)

_COMMODITY_KEYWORDS = [
    "золото",
    "медь",
    "свинец",
    "цинк",
    "серебро",
    "вольфрам",
    "молибден",
    "висмут",
]
_LOCATION_KEYWORDS = [
    "участок",
    "рудный узел",
    "площадь",
    "зона",
    "месторождение",
    "рудопроявление",
]


def _rule_based_fallback(text: str) -> dict[str, Any]:
    text_lower = text.lower()
    summary = text[:1500].strip()
    if len(summary) < 200:
        summary = text.strip()
    minerals = [item for item in _COMMODITY_KEYWORDS if item in text_lower]
    locations = []
    for pattern in _LOCATION_KEYWORDS:
        if pattern in text_lower:
            locations.append(pattern)
    grade_matches = re.findall(r"(\d+(?:[.,]\d+)?)\s*(?:г-?т|г/т|кг|м)", text_lower)
    return {
        "document_summary": summary,
        "minerals": minerals,
        "locations": locations,
        "numeric_grade_mentions": grade_matches,
        "extraction_mode": "rule_based_fallback",
    }


def extract_sites(text: str, llm: LLMClient, system_prompt: str) -> list[Site]:
    try:
        raw = llm.extract_json(system_prompt, text)
    except Exception as exc:  # noqa: BLE001
        fallback = _rule_based_fallback(text)
        fallback["llm_error"] = str(exc)
        raise RuntimeError(f"LLM extraction failed, using rule-based fallback: {exc}") from exc

    # модель может вернуть массив, либо {"sites": [...]}, либо одиночный объект
    if isinstance(raw, dict):
        raw = raw.get("sites", [raw])

    sites: list[Site] = []
    for item in raw:
        try:
            sites.append(Site(**item))
        except (ValidationError, TypeError, ValueError):
            # некорректную запись пропускаем, но конвейер не роняем
            continue
    return sites
