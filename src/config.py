"""Загрузка конфигурации: YAML + переменные окружения из .env."""
from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]


class Config:
    def __init__(self, path: str | Path = "config/config.yaml"):
        load_dotenv(ROOT / ".env")
        with open(ROOT / path, "r", encoding="utf-8") as f:
            self._cfg = yaml.safe_load(f)

        self.base_url = os.environ.get(self._cfg["api"]["base_url_env"])
        self.api_key = os.environ.get(self._cfg["api"]["api_key_env"])
        if not self.base_url:
            self.base_url = os.environ.get("EXTRACT_BASE_URL")
        if not self.api_key:
            self.api_key = os.environ.get("EXTRACT_API_KEY")

        model_override = os.environ.get("ALEM_MODEL")
        if model_override:
            self._cfg["models"]["ocr"] = model_override

        self.ocr_backend = os.environ.get("OCR_BACKEND", "paddle").strip().lower() or "paddle"
        self.ocr_lang = os.environ.get("OCR_LANG", "ru")
        self.extract_base_url = os.environ.get("EXTRACT_BASE_URL") or os.environ.get(self._cfg["api"]["base_url_env"])
        self.extract_api_key = os.environ.get("EXTRACT_API_KEY") or os.environ.get(self._cfg["api"]["api_key_env"])
        self.extract_model = os.environ.get("EXTRACT_MODEL") or self._cfg["models"].get("extract", "qwen3-6")

        m = self._cfg.get("minio", {})

        minio_secure_raw = os.environ.get("MINIO_SECURE")
        if minio_secure_raw is None:
            minio_secure = bool(m.get("secure", True))
        else:
            minio_secure = minio_secure_raw.strip().lower() in ("true", "1", "yes", "y")

        self.minio = {
            "endpoint": os.environ.get(m.get("endpoint_env", "")),
            "access_key": os.environ.get(m.get("access_key_env", "")),
            "secret_key": os.environ.get(m.get("secret_key_env", "")),
            "bucket": os.environ.get(m.get("bucket_env", "")),
            "region": os.environ.get("MINIO_REGION", "us-east-1"),
            "secure": minio_secure,
            "expires_hours": m.get("url_expires_hours", 2),
        }

    @property
    def minio_ready(self) -> bool:
        return all(self.minio.get(k) for k in ("endpoint", "access_key", "secret_key", "bucket"))

    def __getitem__(self, key):
        return self._cfg[key]

    def path(self, key: str) -> Path:
        """Абсолютный путь по ключу из секции paths."""
        return ROOT / self._cfg["paths"][key]
