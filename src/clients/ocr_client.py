"""OCR-клиент поверх Deepseek OCR (OpenAI-совместимый API, llm.alem.ai).

ВАЖНО: Deepseek OCR принимает картинку ТОЛЬКО как публично доступный URL
(HTTP 200, Content-Type image/png|jpeg, сам файл — не HTML). Локальный файл
или base64 через шлюз не пройдут — сначала грузим в MinIO и получаем
presigned-URL (см. storage.py).
"""
from __future__ import annotations

from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential


class OCRClient:
    def __init__(self, base_url: str, api_key: str, model: str, prompt: str):
        self.client = OpenAI(base_url=base_url, api_key=api_key)
        self.model = model
        self.prompt = prompt

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=2, max=20))
    def ocr_url(self, image_url: str) -> str:
        """Распознаёт текст с картинки по публичному URL."""
        resp = self.client.chat.completions.create(
            model=self.model,
            temperature=0,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": image_url}},
                        {"type": "text", "text": self.prompt},
                    ],
                }
            ],
        )
        return resp.choices[0].message.content or ""
