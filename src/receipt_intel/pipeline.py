from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from receipt_intel.parsing import parse_receipt_text
from receipt_intel.storage import init_db, save_processed_receipt


@dataclass(frozen=True)
class PipelineResult:
    status: str
    receipt_id: int | None


def _is_low_confidence(text: str, total: Decimal) -> bool:
    return "???" in text or total == Decimal("0")


def process_uploaded_text(db_path: str | Path, text: str) -> PipelineResult:
    init_db(db_path)
    receipt = parse_receipt_text(text)
    if _is_low_confidence(text, receipt.total):
        return PipelineResult(status="needs_review", receipt_id=None)

    receipt_id = save_processed_receipt(db_path, receipt, source_type="upload")
    return PipelineResult(status="processed", receipt_id=receipt_id)
