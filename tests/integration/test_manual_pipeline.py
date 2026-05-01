from __future__ import annotations

from datetime import date
from decimal import Decimal
import sqlite3

from receipt_intel.analytics import monthly_category_totals
from receipt_intel.pipeline import process_manual_entry


def test_process_manual_entry_processes_vendor_with_two_line_items(sqlite_db_path):
    payload = {
        "vendor": "Landlord LLC",
        "line_items": [
            {"normalized_name": "Rent", "line_total": Decimal("1200.00")},
            {"normalized_name": "Parking", "line_total": Decimal("50.00")},
        ],
    }

    result = process_manual_entry(sqlite_db_path, payload)

    assert result.status == "processed"
    assert result.total == Decimal("1250.00")


def test_process_manual_entry_included_in_dashboard_month_totals(sqlite_db_path):
    payload = {
        "vendor": "Landlord LLC",
        "line_items": [
            {"normalized_name": "Rent", "line_total": Decimal("1200.00")},
            {"normalized_name": "Parking", "line_total": Decimal("50.00")},
        ],
    }

    result = process_manual_entry(sqlite_db_path, payload)

    assert result.status == "processed"

    month = date.today().strftime("%Y-%m")
    rows = monthly_category_totals(sqlite_db_path, month=month)

    assert rows == [{"category": "Housing", "total": 1250.0}]

    with sqlite3.connect(sqlite_db_path) as conn:
        count_with_category = conn.execute(
            "select count(*) from receipt_items where category_id is not null"
        ).fetchone()[0]

    assert count_with_category == 2
