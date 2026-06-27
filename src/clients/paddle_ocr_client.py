"""Local OCR client based on PaddleOCR."""
from __future__ import annotations

from pathlib import Path

import os

os.environ.setdefault("FLAGS_use_mkldnn", "0")
os.environ.setdefault("FLAGS_enable_mkldnn", "false")
os.environ.setdefault("FLAGS_enable_onednn", "false")

from paddleocr import PaddleOCR


class PaddleOCRClient:
    def __init__(self, lang: str = "ru"):
        self.lang = lang
        self._ocr = PaddleOCR(use_angle_cls=True, lang=lang)

    def ocr_image(self, image_path: str | Path) -> str:
        """Recognize text from a local image file and return plain text."""
        result = self._ocr.predict(str(image_path))
        if not result:
            return ""
        lines: list[str] = []
        for page in result:
            if not page:
                continue
            for line in page:
                if not line:
                    continue
                text = line[1][0] if isinstance(line[1], (list, tuple)) and line[1] else ""
                if text:
                    lines.append(str(text))
        return "\n".join(lines)
