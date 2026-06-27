"""Клиент Reranker (bge-reranker-v2-m3).

Эндпоинт /v1/rerank не входит в OpenAI SDK, поэтому обращаемся напрямую.
Применение: опциональный RAG/QA-слой поверх готовой базы — переупорядочивает
найденные чанки по релевантности к запросу.
"""
from __future__ import annotations

import requests
from tenacity import retry, stop_after_attempt, wait_exponential


class RerankClient:
    def __init__(self, base_url: str, api_key: str, model: str = "reranker"):
        self.url = base_url.rstrip("/") + "/rerank"
        self.api_key = api_key
        self.model = model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=20))
    def rerank(self, query: str, documents: list[str], top_n: int = 5) -> dict:
        r = requests.post(
            self.url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={"model": self.model, "query": query,
                  "documents": documents, "top_n": top_n},
            timeout=60,
        )
        r.raise_for_status()
        return r.json()
