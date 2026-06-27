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

_COMMODITY_TERMS = [
    "золото", "золота", "золотой", "золотоносные",
    "медь", "меди",
    "свинец", "свинца",
    "цинк", "цинка",
    "серебро", "серебра",
    "вольфрам", "молибден", "висмут",
]
_LOCATION_PATTERNS = [
    re.compile(r"\bучасток\s+([А-ЯЁа-яё0-9\-.]+(?:\s+[А-ЯЁа-яё0-9\-.]+){0,2})", re.I),
    re.compile(r"\bучастка\s+([А-ЯЁа-яё0-9\-.]+(?:\s+[А-ЯЁа-яё0-9\-.]+){0,2})", re.I),
    re.compile(r"([А-ЯЁа-яё0-9\-.]+(?:\s+[А-ЯЁа-яё0-9\-.]+){0,2})\s+рудный\s+узел", re.I),
    re.compile(r"([А-ЯЁа-яё0-9\-.]+(?:\s+[А-ЯЁа-яё0-9\-.]+){0,2})\s+рудного\s+узла", re.I),
    re.compile(r"([А-ЯЁа-яё0-9\-.]+(?:\s+[А-ЯЁа-яё0-9\-.]+){0,2})\s+площадь", re.I),
    re.compile(r"([А-ЯЁа-яё0-9\-.]+(?:\s+[А-ЯЁа-яё0-9\-.]+){0,2})\s+площади", re.I),
    re.compile(r"([А-ЯЁа-яё0-9\-.]+(?:\s+[А-ЯЁа-яё0-9\-.]+){0,2})\s+рудная\s+зона", re.I),
    re.compile(r"месторождение\s+([А-ЯЁа-яё0-9\-.]+(?:\s+[А-ЯЁа-яё0-9\-.]+){0,2})", re.I),
    re.compile(r"рудопроявление\s+([А-ЯЁа-яё0-9\-.]+(?:\s+[А-ЯЁа-яё0-9\-.]+){0,2})", re.I),
]
_NUMERIC_PATTERNS = [
    re.compile(r"\b(?:до\s+)?(\d+(?:[.,]\d+)?)\s*г-?т\b", re.I),
    re.compile(r"\b(\d+(?:[.,]\d+)?)\s*кг\b", re.I),
    re.compile(r"\b(\d+(?:[.,]\d+)?)\s*м\b", re.I),
    re.compile(r"\b(\d+(?:[.,]\d+)?)\s*(?:до|-)\s*(\d+(?:[.,]\d+)?)\s*м\b", re.I),
]


def _normalize_text(text: str) -> str:
    text = text.replace("```", " ")
    text = text.replace("-\n", "")
    text = text.replace("\n", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _dedup(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        normalized = value.strip().lower()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        out.append(value.strip())
    return out


def _rule_based_fallback(text: str) -> dict[str, Any]:
    cleaned = _normalize_text(text)
    cleaned_lower = cleaned.lower()
    summary = cleaned[:1500].strip() or cleaned.strip()
    minerals = []
    for term in _COMMODITY_TERMS:
        if term in cleaned_lower:
            minerals.append(term)
    locations = []
    for pattern in _LOCATION_PATTERNS:
        for match in pattern.finditer(cleaned):
            value = match.group(1).strip() if match.lastindex else ""
            if value:
                locations.append(value)
    numeric_mentions = []
    for pattern in _NUMERIC_PATTERNS:
        for match in pattern.finditer(cleaned):
            if match.lastindex and match.group(1):
                numeric_mentions.append(match.group(1))
            elif match.lastindex and match.group(2):
                numeric_mentions.append(f"{match.group(1)}-{match.group(2)}")
    return {
        "document_summary": summary,
        "minerals": _dedup(minerals),
        "locations": _dedup(locations),
        "numeric_grade_mentions": _dedup(numeric_mentions),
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
