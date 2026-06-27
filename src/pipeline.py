"""Оркестратор конвейера Track 1 (+ мост к Track 3)."""
from __future__ import annotations

import json

from tqdm import tqdm

from .clients.llm_client import LLMClient
from .clients.ocr_client import OCRClient
from .clients.storage import Storage
from .config import Config
from .extract.coordinates import parse_catalog_text
from .extract.entities import extract_sites
from .ingest.image_loader import load_images
from .ingest.manifest import load_map_index, lookup_name
from .ingest.pdf_to_images import pdf_to_images
from .utils.logging_conf import setup_logging


class Pipeline:
    def __init__(self, cfg: Config | None = None):
        self.cfg = cfg or Config()
        self.log = setup_logging(self.cfg.path("logs"))
        self.ocr = OCRClient(
            self.cfg.base_url, self.cfg.api_key,
            self.cfg["models"]["ocr"], self.cfg["ocr"]["prompt"],
        )
        self.llm = LLMClient(
            self.cfg.base_url, self.cfg.api_key,
            self.cfg["models"]["extract"], self.cfg["extract"]["temperature"],
        )
        if not self.cfg.minio_ready:
            raise RuntimeError(
                "Не настроен MinIO — Deepseek OCR требует публичный URL картинки. "
                "Впишите MINIO_* в .env."
            )
        self.storage = Storage(
            self.cfg.minio["endpoint"], self.cfg.minio["access_key"],
            self.cfg.minio["secret_key"], self.cfg.minio["bucket"],
            self.cfg.minio["secure"],
        )

    def _ocr_local(self, img) -> str:
        """Грузит локальную картинку в MinIO и распознаёт по presigned-URL."""
        url = self.storage.upload_and_url(
            img, expires_hours=self.cfg.minio["expires_hours"]
        )
        return self.ocr.ocr_url(url)

    def _write_json(self, name: str, data) -> None:
        out = self.cfg.path("processed")
        out.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # --- OCR сканов отчётов -> текст ---
    def ocr_reports(self) -> str:
        interim = self.cfg.path("interim")
        texts: list[str] = []
        for pdf in sorted(self.cfg.path("reports").glob("*.pdf")):
            try:
                pages = pdf_to_images(pdf, interim / "pages", self.cfg["ocr"]["dpi"])
                for img in tqdm(pages, desc=pdf.name):
                    texts.append(self._ocr_local(img))
            except Exception as e:  # noqa: BLE001 — логируем и идём дальше
                self.log.warning("OCR report fail %s: %s", pdf.name, e)
        interim.mkdir(parents=True, exist_ok=True)
        full = "\n".join(texts)
        (interim / "reports_text.txt").write_text(full, encoding="utf-8")
        return full

    # --- текст -> JSON участков ---
    def extract(self, text: str) -> list[dict]:
        sites = extract_sites(text, self.llm, self.cfg["extract"]["system_prompt"])
        data = [s.model_dump() for s in sites]
        self._write_json("sites.json", data)
        self.log.info("Извлечено участков: %d", len(data))
        return data

    # --- OCR плиток карт -> подписи (кросс-валидация + слой Track 3) ---
    def ocr_maps(self) -> dict[str, dict]:
        maps_dir = self.cfg.path("maps")
        index = load_map_index(
            self.cfg.path("reference") / self.cfg["reference"]["map_index"]
        )
        labels: dict[str, dict] = {}
        for img in tqdm(load_images(maps_dir), desc="map tiles"):
            rel = img.relative_to(maps_dir)            # напр. p_1/1.jpg
            folder = rel.parts[0] if len(rel.parts) > 1 else ""
            try:
                labels[str(rel)] = {
                    "map_name": lookup_name(index, folder, img.name),
                    "text": self._ocr_local(img),
                }
            except Exception as e:  # noqa: BLE001
                self.log.warning("OCR map fail %s: %s", rel, e)
        self._write_json("map_labels.json", labels)
        return labels

    # --- OCR листа условных обозначений -> словарь {символ: значение} ---
    def ocr_legend(self) -> dict:
        ref = self.cfg.path("reference")
        # картинки легенды лежат в reference/ (всё, кроме CSV-перечня)
        parts = []
        for img in load_images(ref):
            try:
                parts.append(self._ocr_local(img))
            except Exception as e:  # noqa: BLE001
                self.log.warning("OCR legend fail %s: %s", img.name, e)
        text = "\n".join(parts)
        interim = self.cfg.path("interim")
        interim.mkdir(parents=True, exist_ok=True)
        (interim / "legend_text.txt").write_text(text, encoding="utf-8")
        glossary = {}
        if text.strip():
            try:
                glossary = self.llm.extract_json(self.cfg["legend"]["system_prompt"], text)
            except Exception as e:  # noqa: BLE001
                self.log.warning("Legend glossary build fail: %s", e)
        self._write_json("glossary.json", glossary)
        self.log.info("Терминов в глоссарии: %d", len(glossary) if isinstance(glossary, dict) else 0)
        return glossary

    # --- каталог координат -> WGS84 ---
    def coords(self) -> list[dict]:
        interim = self.cfg.path("interim")
        cat_text = ""
        for pdf in sorted(self.cfg.path("catalogs").glob("*.pdf")):
            try:
                pages = pdf_to_images(pdf, interim / "catalog_pages", self.cfg["ocr"]["dpi"])
                for img in pages:
                    cat_text += self._ocr_local(img) + "\n"
            except Exception as e:  # noqa: BLE001
                self.log.warning("OCR catalog fail %s: %s", pdf.name, e)
        coords = parse_catalog_text(cat_text)
        self._write_json("coordinates.json", coords)
        self.log.info("Распознано координатных точек: %d", len(coords))
        return coords

    def run(self, stage: str = "all") -> None:
        text = ""
        if stage in ("ocr", "extract", "all"):
            text = self.ocr_reports()
        if stage in ("extract", "all"):
            self.extract(text)
        if stage in ("legend", "all"):
            self.ocr_legend()
        if stage in ("maps", "all"):
            self.ocr_maps()
        if stage in ("coords", "all"):
            self.coords()
