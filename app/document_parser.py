"""Document ingestion: extract text from PDFs, images, DOCX, and plain text."""
from __future__ import annotations
import base64
import os
from pathlib import Path


def extract_text_from_pdf(file_path: str | Path) -> str:
    """Extract text from a PDF using PyMuPDF."""
    import fitz
    doc = fitz.open(str(file_path))
    text_parts = []
    for page in doc:
        text_parts.append(page.get_text())
    doc.close()
    return "\n".join(text_parts).strip()


def extract_text_from_docx(file_path: str | Path) -> str:
    """Extract text from a DOCX file."""
    from docx import Document
    doc = Document(str(file_path))
    return "\n".join(p.text for p in doc.paragraphs).strip()


def read_text_file(file_path: str | Path) -> str:
    """Read plain text file."""
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        return f.read().strip()


def encode_image_base64(file_path: str | Path) -> tuple[str, str]:
    """Encode image to base64 and determine media type."""
    ext = Path(file_path).suffix.lower()
    media_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }
    media_type = media_types.get(ext, "image/jpeg")
    with open(file_path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    return data, media_type


def ingest_file(file_path: str | Path) -> dict:
    """Ingest a single file and return its content in a format suitable for Claude.

    Returns:
        dict with keys:
        - filename: str
        - type: "text" | "image"
        - content: str (text content or base64 data)
        - media_type: str (for images)
    """
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        text = extract_text_from_pdf(path)
        if text.strip():
            return {"filename": path.name, "type": "text", "content": text}
        # If PDF has no extractable text (scanned), treat as image
        return _pdf_to_image(path)

    elif ext in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        data, media_type = encode_image_base64(path)
        return {"filename": path.name, "type": "image", "content": data, "media_type": media_type}

    elif ext in (".docx",):
        text = extract_text_from_docx(path)
        return {"filename": path.name, "type": "text", "content": text}

    elif ext in (".txt", ".md", ".eml", ".csv"):
        text = read_text_file(path)
        return {"filename": path.name, "type": "text", "content": text}

    else:
        # Try as text
        try:
            text = read_text_file(path)
            return {"filename": path.name, "type": "text", "content": text}
        except Exception:
            return {"filename": path.name, "type": "text", "content": f"[File non leggibile: {path.name}]"}


def _pdf_to_image(path: Path) -> dict:
    """Convert first page of a scanned PDF to image for Claude vision."""
    import fitz
    doc = fitz.open(str(path))
    page = doc[0]
    pix = page.get_pixmap(dpi=200)
    img_data = base64.b64encode(pix.tobytes("png")).decode("utf-8")
    doc.close()
    return {"filename": path.name, "type": "image", "content": img_data, "media_type": "image/png"}


def ingest_case_folder(folder_path: str | Path) -> list[dict]:
    """Ingest all files from a case folder."""
    folder = Path(folder_path)
    if not folder.is_dir():
        raise ValueError(f"Not a directory: {folder}")

    files = sorted(folder.iterdir())
    results = []
    for f in files:
        if f.is_file() and not f.name.startswith(".") and f.name != "_meta.txt":
            results.append(ingest_file(f))
    return results
