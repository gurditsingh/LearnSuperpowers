from __future__ import annotations

from decimal import Decimal

from receipt_intel.parsing import parse_receipt_text


def test_parse_receipt_text_normalizes_sample_fixture():
    text = (
        "Corner Market\n"
        "Milk 2% 4.50\n"
        "Bread 13.00\n"
        "Subtotal 17.50\n"
        "Tax 1.25\n"
        "Total 18.75\n"
    )

    receipt = parse_receipt_text(text)

    assert receipt.vendor_name == "Corner Market"
    assert receipt.subtotal == Decimal("17.50")
    assert receipt.tax == Decimal("1.25")
    assert receipt.total == Decimal("18.75")
    assert [item.normalized_name for item in receipt.line_items] == ["Milk 2%", "Bread"]
    assert [item.line_total for item in receipt.line_items] == [
        Decimal("4.50"),
        Decimal("13.00"),
    ]


def test_parse_receipt_text_keeps_items_that_start_with_summary_words():
    text = (
        "Corner Market\n"
        "Taxi 2.00\n"
        "Total Wine 8.00\n"
        "Subtotal 10.00\n"
        "Tax 0.75\n"
        "Total 10.75\n"
    )

    receipt = parse_receipt_text(text)

    assert [item.normalized_name for item in receipt.line_items] == [
        "Taxi",
        "Total Wine",
    ]


def test_parse_receipt_text_ignores_vendor_header_even_with_trailing_number():
    text = (
        "Corner Market 123\n"
        "Milk 2% 4.50\n"
        "Subtotal 4.50\n"
        "Tax 0.00\n"
        "Total 4.50\n"
    )

    receipt = parse_receipt_text(text)

    assert receipt.vendor_name == "Corner Market 123"
    assert [item.normalized_name for item in receipt.line_items] == ["Milk 2%"]


def test_parser_handles_currency_symbol_and_commas():
    text = (
        "Corner Market\n"
        "TOTAL: $1,234.56\n"
    )

    receipt = parse_receipt_text(text)

    assert receipt.total == Decimal("1234.56")


def test_parser_rejects_malformed_comma_grouping_in_header_total():
    text = (
        "Corner Market\n"
        "TOTAL: $12,34\n"
    )

    receipt = parse_receipt_text(text)

    assert receipt.total == Decimal("0")


def test_parser_rejects_malformed_comma_grouping_in_line_item_amount():
    text = (
        "Corner Market\n"
        "Widget 1,2,3.45\n"
        "TOTAL: 0.00\n"
    )

    receipt = parse_receipt_text(text)

    assert receipt.total == Decimal("0.00")
    assert receipt.line_items == []
