"""PDF (скан) -> PNG постранично, через PyMuPDF."""
from __future__ import annotations

from pathlib import Path

import fitz  # PyMuPDF


def pdf_to_images(pdf_path: str | Path, out_dir: str | Path, dpi: int = 300) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(pdf_path)
    mat = fitz.Matrix(dpi / 72, dpi / 72)
    stem = Path(pdf_path).stem
    paths: list[Path] = []
    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=mat)
        out = out_dir / f"{stem}_p{i + 1:03d}.png"
        pix.save(out)
        paths.append(out)
    doc.close()
    return paths
