"""Клиент эмбеддингов (модель text-1024, jina-embeddings-v3, 1024 dim).

Применение в проекте: одно и то же название участка в разных источниках
записано по-разному (отчёт / подписи карт / каталог / OCR-искажения).
Считаем эмбеддинги и матчим по косинусной близости — связываем источники,
когда строки не совпадают побуквенно.
"""
from __future__ import annotations

from openai import OpenAI


class EmbeddingsClient:
    def __init__(self, base_url: str, api_key: str, model: str):
        self.client = OpenAI(base_url=base_url, api_key=api_key)
        self.model = model

    def embed(self, text: str) -> list[float]:
        r = self.client.embeddings.create(model=self.model, input=text)
        return r.data[0].embedding

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        r = self.client.embeddings.create(model=self.model, input=texts)
        return [d.embedding for d in r.data]
