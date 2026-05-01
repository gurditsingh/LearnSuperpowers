from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path
import sqlite3

from receipt_intel.analytics import monthly_category_totals
from receipt_intel.pipeline import process_uploaded_file, process_uploaded_text


def test_process_uploaded_text_routes_low_confidence_to_needs_review(sqlite_db_path):
    result = process_uploaded_text(
        sqlite_db_path,
        "Corner Market\nItem ???\nTotal 0.00\n",
    )

    assert result.status == "needs_review"
    assert isinstance(result.receipt_id, int)

    with sqlite3.connect(sqlite_db_path) as conn:
        conn.row_factory = sqlite3.Row
        receipt = conn.execute("select * from receipts").fetchone()

    assert receipt["status"] == "needs_review"
    assert receipt["error_summary"] == "Low confidence extraction"


def test_process_uploaded_text_persists_clean_upload(sqlite_db_path):
    text = Path("tests/fixtures/text_pdf_sample.txt").read_text()

    result = process_uploaded_text(sqlite_db_path, text)

    assert result.status == "processed"
    assert isinstance(result.receipt_id, int)

    with sqlite3.connect(sqlite_db_path) as conn:
        conn.row_factory = sqlite3.Row
        receipt = conn.execute("select * from receipts").fetchone()
        items = conn.execute("select * from receipt_items order by id").fetchall()

    assert receipt["source_type"] == "upload"
    assert receipt["vendor_name"] == "Corner Market"
    assert receipt["total"] == "18.75"
    assert receipt["status"] == "processed"
    assert len(items) == 2
    assert [item["normalized_name"] for item in items] == ["Milk 2%", "Bread"]
    assert [item["raw_text"] for item in items] == ["Milk 2% 4.50", "Bread 13.00"]
    assert [item["line_total"] for item in items] == ["4.50", "13.00"]


def test_process_uploaded_text_included_in_dashboard_month_totals(sqlite_db_path):
    text = Path("tests/fixtures/text_pdf_sample.txt").read_text()

    result = process_uploaded_text(sqlite_db_path, text)

    assert result.status == "processed"

    month = date.today().isoformat()
    rows = monthly_category_totals(sqlite_db_path, month=month)

    assert rows == [
        {"category": "Food", "total": 4.5},
        {"category": "Other", "total": 13.0},
    ]


def test_process_uploaded_file_handles_txt_path(sqlite_db_path, tmp_path):
    upload_path = tmp_path / "receipt.txt"
    upload_path.write_text(Path("tests/fixtures/text_pdf_sample.txt").read_text())

    result = process_uploaded_file(sqlite_db_path, upload_path)

    assert result.status == "processed"
    assert isinstance(result.receipt_id, int)


def test_process_uploaded_file_marks_failed_for_unsupported_type(sqlite_db_path, tmp_path):
    upload_path = tmp_path / "receipt.csv"
    upload_path.write_text("vendor,total\nx,1\n")

    result = process_uploaded_file(sqlite_db_path, upload_path)

    assert result.status == "failed"
    assert isinstance(result.receipt_id, int)
    with sqlite3.connect(sqlite_db_path) as conn:
        conn.row_factory = sqlite3.Row
        receipt = conn.execute(
            "select status, error_summary from receipts where id = ?",
            (result.receipt_id,),
        ).fetchone()
    assert receipt["status"] == "failed"
    assert "unsupported file type" in (receipt["error_summary"] or "")
