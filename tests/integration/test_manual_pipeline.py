from __future__ import annotations

from decimal import Decimal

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
