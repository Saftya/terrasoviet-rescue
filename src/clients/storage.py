"""MinIO (S3) хранилище: загрузка картинок и выдача публичных URL для OCR.

Deepseek OCR требует публично доступный URL картинки. Локальные файлы
(страницы PDF, плитки карт) сначала грузим сюда, затем отдаём presigned-URL —
он публичный, временный и с правильным Content-Type.
"""
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from minio import Minio
from minio.error import S3Error

_CT = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
    ".tif": "image/tiff", ".tiff": "image/tiff",
}


class Storage:
    def __init__(self, endpoint: str, access_key: str, secret_key: str,
                 bucket: str, secure: bool = True, region: str | None = None):
        self.client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
            region=region or "us-east-1",
        )
        self.bucket = bucket

    def upload_and_url(self, local_path: str | Path,
                       object_name: str | None = None,
                       expires_hours: int = 2) -> str:
        """Загружает файл и возвращает временный публичный URL."""
        local_path = Path(local_path)
        object_name = object_name or f"ocr/{local_path.name}"
        content_type = _CT.get(local_path.suffix.lower(), "image/png")
        try:
            self.client.fput_object(
                self.bucket, object_name, str(local_path), content_type=content_type
            )
            return self.client.presigned_get_object(
                self.bucket, object_name, expires=timedelta(hours=expires_hours)
            )
        except S3Error as exc:
            raise RuntimeError(
                f"MinIO upload failed for bucket '{self.bucket}': {exc}"
            ) from exc
