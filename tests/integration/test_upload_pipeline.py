from __future__ import annotations

import sqlite3
from pathlib import Path

from receipt_intel.pipeline import process_uploaded_text


def test_process_uploaded_text_routes_low_confidence_to_needs_review(sqlite_db_path):
    result = process_uploaded_text(
        sqlite_db_path,
        "Corner Market\nItem ???\nTotal 0.00\n",
    )

    assert result.status == "needs_review"
    assert result.receipt_id is None

    with sqlite3.connect(sqlite_db_path) as conn:
        count = conn.execute("select count(*) from receipts").fetchone()[0]

    assert count == 0


def test_process_uploaded_text_persists_clean_upload(sqlite_db_path):
    text = Path("tests/fixtures/text_pdf_sample.txt").read_text()

    result = process_uploaded_text(sqlite_db_path, text)

    assert result.status == "processed"
    assert isinstance(result.receipt_id, int)

    with sqlite3.connect(sqlite_db_path) as conn:
        conn.row_factory = sqlite3.Row
        receipt = conn.execute("select * from receipts").fetchone()

    assert receipt["source_type"] == "upload"
    assert receipt["status"] == "processed"
