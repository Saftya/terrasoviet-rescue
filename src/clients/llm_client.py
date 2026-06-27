"""LLM-клиент для извлечения сущностей: текст -> строгий JSON."""
from __future__ import annotations

import json
import re

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover - depends on environment availability
    OpenAI = None

try:
    from tenacity import retry, stop_after_attempt, wait_exponential
except ImportError:  # pragma: no cover - depends on environment availability
    def retry(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

    def stop_after_attempt(*args, **kwargs):
        return None

    def wait_exponential(*args, **kwargs):
        return None

_FENCE = re.compile(r"```(?:json)?|```", re.IGNORECASE)


def _safe_json(raw: str):
    """Снимаем markdown-обёртку и парсим JSON; при сбое ищем первый JSON в тексте."""
    cleaned = _FENCE.sub("", raw).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        m = re.search(r"(\[.*\]|\{.*\})", cleaned, re.DOTALL)
        if m:
            return json.loads(m.group(1))
        raise


class LLMClient:
    def __init__(self, base_url: str, api_key: str, model: str, temperature: float = 0.0):
        if OpenAI is None:
            raise RuntimeError("openai package is not installed")
        self.client = OpenAI(base_url=base_url, api_key=api_key)
        self.model = model
        self.temperature = temperature

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=20))
    def extract_json(self, system_prompt: str, user_text: str):
        resp = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text},
            ],
        )
        return _safe_json(resp.choices[0].message.content or "")
