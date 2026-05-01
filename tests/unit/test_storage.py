from __future__ import annotations

import sqlite3
from decimal import Decimal

import pytest

from receipt_intel.schemas import LineItemModel, ReceiptNormalized
from receipt_intel.storage import init_db, save_processed_receipt


def test_init_db_creates_required_tables(sqlite_db_path):
    init_db(sqlite_db_path)

    with sqlite3.connect(sqlite_db_path) as conn:
        tables = {
            row[0]
            for row in conn.execute(
                "select name from sqlite_master where type = 'table'"
            )
        }

    assert "receipts" in tables
    assert "receipt_items" in tables


def test_save_processed_receipt_rejects_invalid_source_type(sqlite_db_path):
    init_db(sqlite_db_path)
    receipt = ReceiptNormalized(
        vendor_name="Corner Market",
        total=Decimal("18.50"),
        subtotal=Decimal("17.25"),
        tax=Decimal("1.25"),
        line_items=[
            LineItemModel(
                raw_text="Milk 2%",
                normalized_name="Milk",
                quantity=Decimal("1"),
                unit_price=Decimal("4.50"),
                line_total=Decimal("4.50"),
            )
        ],
    )

    with pytest.raises(ValueError, match="source_type"):
        save_processed_receipt(sqlite_db_path, receipt, source_type="api")


def test_save_processed_receipt_inserts_receipt_and_items(sqlite_db_path):
    init_db(sqlite_db_path)

    receipt = ReceiptNormalized(
        vendor_name="Corner Market",
        total=Decimal("18.50"),
        subtotal=Decimal("17.25"),
        tax=Decimal("1.25"),
        line_items=[
            LineItemModel(
                raw_text="Milk 2%",
                normalized_name="Milk",
                quantity=Decimal("1"),
                unit_price=Decimal("4.50"),
                line_total=Decimal("4.50"),
            ),
            LineItemModel(
                raw_text="Bread",
                normalized_name="Bread",
                quantity=Decimal("2"),
                unit_price=Decimal("7.00"),
                line_total=Decimal("14.00"),
            ),
        ],
    )

    receipt_id = save_processed_receipt(sqlite_db_path, receipt, source_type="upload")

    assert isinstance(receipt_id, int)

    with sqlite3.connect(sqlite_db_path) as conn:
        conn.row_factory = sqlite3.Row
        receipts = conn.execute("select * from receipts").fetchall()
        items = conn.execute("select * from receipt_items order by id").fetchall()

    assert len(receipts) == 1
    assert receipts[0]["source_type"] == "upload"
    assert receipts[0]["vendor_name"] == "Corner Market"
    assert receipts[0]["subtotal"] == "17.25"
    assert receipts[0]["tax"] == "1.25"
    assert receipts[0]["total"] == "18.50"
    assert receipts[0]["status"] == "processed"

    assert len(items) == 2
    assert [item["normalized_name"] for item in items] == ["Milk", "Bread"]
    assert [item["raw_text"] for item in items] == ["Milk 2%", "Bread"]
    assert [item["quantity"] for item in items] == ["1", "2"]
    assert [item["unit_price"] for item in items] == ["4.50", "7.00"]
    assert [item["line_total"] for item in items] == ["4.50", "14.00"]
    assert [item["receipt_id"] for item in items] == [receipt_id, receipt_id]
