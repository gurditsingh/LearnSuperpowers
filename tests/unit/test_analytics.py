from __future__ import annotations

import sqlite3

from receipt_intel.analytics import (
    monthly_category_totals,
    monthly_item_totals,
    monthly_status_counts,
    monthly_subcategory_totals,
    monthly_vendor_totals,
)
from receipt_intel.storage import init_db


def _insert_receipt(
    conn: sqlite3.Connection,
    *,
    uploaded_at: str,
    purchase_date: str,
    vendor_name: str,
    status: str,
) -> int:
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
            uploaded_at,
            vendor_name,
            purchase_date,
            None,
            "USD",
            "0.00",
            "0.00",
            "0.00",
            None,
            status,
            None,
            None,
        ),
    )
    return int(conn.execute("select last_insert_rowid()").fetchone()[0])


def _insert_item(
    conn: sqlite3.Connection,
    *,
    receipt_id: int,
    raw_text: str,
    normalized_name: str,
    line_total: str,
    category_id: int | None = None,
) -> None:
    conn.execute(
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
        (
            receipt_id,
            raw_text,
            normalized_name,
            None,
            None,
            line_total,
            category_id,
            None,
            None,
            None,
        ),
    )


def test_monthly_category_totals_returns_empty_list_for_empty_db(tmp_path):
    db_path = tmp_path / "app.db"

    rows = monthly_category_totals(db_path, month="2026-04")

    assert rows == []


def test_monthly_category_totals_excludes_needs_review_and_failed(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    with sqlite3.connect(db_path) as conn:
        processed_receipt_id = _insert_receipt(
            conn,
            uploaded_at="2026-04-02T10:00:00+00:00",
            purchase_date="2026-04-02",
            vendor_name="Corner Market",
            status="processed",
        )
        needs_review_receipt_id = _insert_receipt(
            conn,
            uploaded_at="2026-04-03T10:00:00+00:00",
            purchase_date="2026-04-03",
            vendor_name="Corner Market",
            status="needs_review",
        )
        failed_receipt_id = _insert_receipt(
            conn,
            uploaded_at="2026-04-04T10:00:00+00:00",
            purchase_date="2026-04-04",
            vendor_name="Corner Market",
            status="failed",
        )

        _insert_item(
            conn,
            receipt_id=processed_receipt_id,
            raw_text="Milk",
            normalized_name="Milk",
            line_total="10.00",
        )
        _insert_item(
            conn,
            receipt_id=needs_review_receipt_id,
            raw_text="Milk",
            normalized_name="Milk",
            line_total="7.00",
        )
        _insert_item(
            conn,
            receipt_id=failed_receipt_id,
            raw_text="Milk",
            normalized_name="Milk",
            line_total="5.00",
        )
        conn.commit()

    rows = monthly_category_totals(db_path, month="2026-04")

    assert rows == [{"category": "Food", "total": 10.0}]


def test_monthly_category_totals_derives_categories_when_ids_are_missing(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    with sqlite3.connect(db_path) as conn:
        food_receipt_id = _insert_receipt(
            conn,
            uploaded_at="2026-04-05T10:00:00+00:00",
            purchase_date="2026-04-05",
            vendor_name="Corner Market",
            status="processed",
        )
        _insert_item(
            conn,
            receipt_id=food_receipt_id,
            raw_text="Milk 2%",
            normalized_name="Milk 2%",
            line_total="4.50",
        )
        housing_receipt_id = _insert_receipt(
            conn,
            uploaded_at="2026-04-06T10:00:00+00:00",
            purchase_date="2026-04-06",
            vendor_name="Landlord LLC",
            status="processed",
        )
        _insert_item(
            conn,
            receipt_id=housing_receipt_id,
            raw_text="Monthly rent",
            normalized_name="Monthly Rent",
            line_total="1200.00",
        )
        conn.commit()

    rows = monthly_category_totals(db_path, month="2026-04")

    assert rows == [
        {"category": "Food", "total": 4.5},
        {"category": "Housing", "total": 1200.0},
    ]


def test_dashboard_rollups_include_vendor_subcategory_item_and_status(tmp_path):
    db_path = tmp_path / "app.db"
    init_db(db_path)

    with sqlite3.connect(db_path) as conn:
        processed_receipt_id = _insert_receipt(
            conn,
            uploaded_at="2026-04-02T10:00:00+00:00",
            purchase_date="2026-04-02",
            vendor_name="Corner Market",
            status="processed",
        )
        needs_review_receipt_id = _insert_receipt(
            conn,
            uploaded_at="2026-04-03T10:00:00+00:00",
            purchase_date="2026-04-03",
            vendor_name="Corner Market",
            status="needs_review",
        )

        conn.execute("insert into categories (name, is_seeded) values ('Food', 0)")
        category_id = conn.execute("select last_insert_rowid()").fetchone()[0]
        conn.execute(
            "insert into subcategories (category_id, name, is_seeded) values (?, 'Groceries', 0)",
            (category_id,),
        )
        subcategory_id = conn.execute("select last_insert_rowid()").fetchone()[0]

        conn.execute(
            """
            insert into receipt_items (
                receipt_id, raw_text, normalized_name, quantity, unit_price, line_total,
                category_id, subcategory_id, item_confidence, category_confidence
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                processed_receipt_id,
                "Milk",
                "Milk",
                None,
                None,
                "10.00",
                category_id,
                subcategory_id,
                None,
                0.9,
            ),
        )
        conn.execute(
            """
            insert into receipt_items (
                receipt_id, raw_text, normalized_name, quantity, unit_price, line_total,
                category_id, subcategory_id, item_confidence, category_confidence
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                needs_review_receipt_id,
                "Milk",
                "Milk",
                None,
                None,
                "7.00",
                category_id,
                subcategory_id,
                None,
                0.9,
            ),
        )
        conn.commit()

    assert monthly_subcategory_totals(db_path, month="2026-04") == [
        {"subcategory": "Groceries", "total": 10.0}
    ]
    assert monthly_vendor_totals(db_path, month="2026-04") == [
        {"vendor": "Corner Market", "total": 10.0}
    ]
    assert monthly_item_totals(db_path, month="2026-04") == [
        {"item": "Milk", "total": 10.0}
    ]
    assert monthly_status_counts(db_path, month="2026-04") == [
        {"status": "needs_review", "count": 1},
        {"status": "processed", "count": 1},
    ]
