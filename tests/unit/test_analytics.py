from __future__ import annotations

import sqlite3

from receipt_intel.analytics import monthly_category_totals
from receipt_intel.storage import init_db


def test_analytics_excludes_needs_review_and_failed(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            insert into receipts (
                source_type,
                source_file_path,
                file_type,
                uploaded_at,
                vendor_name,
                purchase_date,
                purchase_time,
                currency,
                subtotal,
                tax,
                total,
                overall_confidence,
                status,
                error_summary,
                note
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "upload",
                None,
                None,
                "2026-04-02T10:00:00+00:00",
                "Corner Market",
                "2026-04-02",
                None,
                "USD",
                "10.00",
                "0.00",
                "10.00",
                None,
                "processed",
                None,
                None,
            ),
        )
        processed_receipt_id = conn.execute("select last_insert_rowid()").fetchone()[0]
        conn.execute(
            """
            insert into receipts (
                source_type,
                source_file_path,
                file_type,
                uploaded_at,
                vendor_name,
                purchase_date,
                purchase_time,
                currency,
                subtotal,
                tax,
                total,
                overall_confidence,
                status,
                error_summary,
                note
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "upload",
                None,
                None,
                "2026-04-03T10:00:00+00:00",
                "Corner Market",
                "2026-04-03",
                None,
                "USD",
                "7.00",
                "0.00",
                "7.00",
                None,
                "needs_review",
                None,
                None,
            ),
        )
        needs_review_receipt_id = conn.execute("select last_insert_rowid()").fetchone()[0]
        conn.execute(
            """
            insert into receipts (
                source_type,
                source_file_path,
                file_type,
                uploaded_at,
                vendor_name,
                purchase_date,
                purchase_time,
                currency,
                subtotal,
                tax,
                total,
                overall_confidence,
                status,
                error_summary,
                note
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "upload",
                None,
                None,
                "2026-04-04T10:00:00+00:00",
                "Corner Market",
                "2026-04-04",
                None,
                "USD",
                "5.00",
                "0.00",
                "5.00",
                None,
                "failed",
                None,
                None,
            ),
        )
        failed_receipt_id = conn.execute("select last_insert_rowid()").fetchone()[0]

        conn.executemany(
            """
            insert into receipt_items (
                receipt_id,
                raw_text,
                normalized_name,
                quantity,
                unit_price,
                line_total,
                category_id,
                subcategory_id,
                item_confidence,
                category_confidence
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    processed_receipt_id,
                    "Milk",
                    "Milk",
                    None,
                    None,
                    "10.00",
                    1,
                    None,
                    None,
                    None,
                ),
                (
                    needs_review_receipt_id,
                    "Bread",
                    "Bread",
                    None,
                    None,
                    "7.00",
                    1,
                    None,
                    None,
                    None,
                ),
                (
                    failed_receipt_id,
                    "Eggs",
                    "Eggs",
                    None,
                    None,
                    "5.00",
                    1,
                    None,
                    None,
                    None,
                ),
            ],
        )
        conn.commit()

    rows = monthly_category_totals(db_path, month="2026-04")

    assert rows == [{"category_id": 1, "total": "10.00"}]


def test_monthly_category_totals_returns_list(tmp_path):
    db_path = tmp_path / "app.db"

    rows = monthly_category_totals(db_path, month="2026-04")

    assert isinstance(rows, list)
