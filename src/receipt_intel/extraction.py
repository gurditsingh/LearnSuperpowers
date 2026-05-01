from __future__ import annotations

from pathlib import Path

SUPPORTED_UPLOAD_SUFFIXES = {".txt", ".pdf", ".png", ".jpg", ".jpeg"}


def validate_upload_path(path: str | Path) -> Path:
    upload_path = Path(path)
    suffix = upload_path.suffix.lower()
    if suffix not in SUPPORTED_UPLOAD_SUFFIXES:
        raise ValueError(f"unsupported file type: {suffix or '<none>'}")
    return upload_path


def extract_text_from_file(path: str | Path) -> str:
    upload_path = validate_upload_path(path)
    suffix = upload_path.suffix.lower()
    if suffix == ".txt":
        return upload_path.read_text(encoding="utf-8")
    if suffix == ".pdf":
        import pdfplumber

        with pdfplumber.open(upload_path) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
        return "\n".join(pages).strip()
    from PIL import Image
    import pytesseract

    with Image.open(upload_path) as image:
        return pytesseract.image_to_string(image).strip()
