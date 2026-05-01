from __future__ import annotations

from decimal import Decimal

from receipt_intel.parsing import parse_receipt_text


def test_parse_receipt_text_normalizes_sample_fixture():
    text = (
        "Corner Market\n"
        "Milk 2% 4.50\n"
        "Bread 14.00\n"
        "Subtotal 17.25\n"
        "Tax 1.25\n"
        "Total 18.50\n"
    )

    receipt = parse_receipt_text(text)

    assert receipt.vendor_name == "Corner Market"
    assert receipt.subtotal == Decimal("17.25")
    assert receipt.tax == Decimal("1.25")
    assert receipt.total == Decimal("18.50")
    assert [item.normalized_name for item in receipt.line_items] == ["Milk 2%", "Bread"]
    assert [item.line_total for item in receipt.line_items] == [
        Decimal("4.50"),
        Decimal("14.00"),
    ]
