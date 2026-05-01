from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from receipt_intel.categorization import categorize_item
from receipt_intel.parsing import parse_receipt_text
from receipt_intel.schemas import ManualEntryModel, ReceiptNormalized
from receipt_intel.storage import init_db, save_processed_receipt, save_receipt


@dataclass(frozen=True)
class PipelineResult:
    status: str
    receipt_id: int | None


@dataclass(frozen=True)
class ManualResult:
    status: str
    receipt_id: int | None
    total: Decimal


def _is_low_confidence(text: str, total: Decimal) -> bool:
    return "???" in text or total == Decimal("0")


def process_uploaded_text(db_path: str | Path, text: str) -> PipelineResult:
    init_db(db_path)
    receipt = parse_receipt_text(text)
    item_categories = [
        (
            suggestion.category,
            suggestion.subcategory,
            suggestion.confidence,
        )
        for suggestion in [
            categorize_item(receipt.vendor_name, item.normalized_name)
            for item in receipt.line_items
        ]
    ]
    if _is_low_confidence(text, receipt.total):
        receipt_id = save_receipt(
            db_path,
            receipt,
            source_type="upload",
            status="needs_review",
            error_summary="Low confidence extraction",
            item_categories=item_categories,
        )
        return PipelineResult(status="needs_review", receipt_id=receipt_id)

    receipt_id = save_processed_receipt(
        db_path,
        receipt,
        source_type="upload",
        item_categories=item_categories,
    )
    return PipelineResult(status="processed", receipt_id=receipt_id)


def process_manual_entry(db_path: str | Path, payload: dict) -> ManualResult:
    init_db(db_path)
    manual_entry = ManualEntryModel.model_validate(payload)

    item_categories = [
        (
            suggestion.category,
            suggestion.subcategory,
            suggestion.confidence,
        )
        for suggestion in [
            categorize_item(manual_entry.vendor, item.normalized_name)
            for item in manual_entry.line_items
        ]
    ]

    receipt = ReceiptNormalized(
        vendor_name=manual_entry.vendor,
        purchase_date=manual_entry.purchase_date,
        purchase_time=manual_entry.purchase_time,
        total=manual_entry.total,
        line_items=manual_entry.line_items,
    )
    receipt_id = save_processed_receipt(
        db_path,
        receipt,
        source_type="manual",
        item_categories=item_categories,
    )
    return ManualResult(status="processed", receipt_id=receipt_id, total=manual_entry.total)
