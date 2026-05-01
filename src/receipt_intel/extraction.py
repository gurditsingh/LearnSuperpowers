from __future__ import annotations

from pathlib import Path


def extract_text_from_file(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")
