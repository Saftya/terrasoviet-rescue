"""Извлечение сущностей из OCR-текста через LLM + валидация схемой."""
from __future__ import annotations

from pydantic import ValidationError

from ..clients.llm_client import LLMClient
from .schema import Site


def extract_sites(text: str, llm: LLMClient, system_prompt: str) -> list[Site]:
    raw = llm.extract_json(system_prompt, text)

    # модель может вернуть массив, либо {"sites": [...]}, либо одиночный объект
    if isinstance(raw, dict):
        raw = raw.get("sites", [raw])

    sites: list[Site] = []
    for item in raw:
        try:
            sites.append(Site(**item))
        except (ValidationError, TypeError):
            # некорректную запись пропускаем, но конвейер не роняем
            continue
    return sites
