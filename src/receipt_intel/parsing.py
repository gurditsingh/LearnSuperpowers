from __future__ import annotations

import re
from decimal import Decimal

from receipt_intel.schemas import LineItemModel, ReceiptNormalized

_MONEY_RE = re.compile(r"(?P<value>\d+(?:\.\d{1,2})?)$")
_SUMMARY_LABELS = {"subtotal", "tax", "total"}


def _parse_money(text: str) -> Decimal | None:
    match = _MONEY_RE.search(text.strip())
    if not match:
        return None
    return Decimal(match.group("value"))


def _parse_header_value(lines: list[str], label: str) -> Decimal | None:
    header_re = re.compile(
        rf"^(?P<label>{re.escape(label)})(?:\s*[:\-]?\s*)(?P<value>\d+(?:\.\d{{1,2}})?)$",
        re.IGNORECASE,
    )
    for line in lines:
        match = header_re.fullmatch(line.strip())
        if match:
            return Decimal(match.group("value"))
    return None


def _parse_line_item(line: str) -> LineItemModel | None:
    if "???" in line:
        return None
    parts = line.rsplit(" ", 1)
    if len(parts) != 2:
        return None
    name, amount_text = parts
    try:
        amount = Decimal(amount_text)
    except Exception:
        return None
    if not name.strip():
        return None
    if name.lower() in _SUMMARY_LABELS:
        return None
    return LineItemModel(raw_text=line.strip(), normalized_name=name.strip(), line_total=amount)


def parse_receipt_text(text: str) -> ReceiptNormalized:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    vendor_name = lines[0] if lines else "Unknown"

    subtotal = _parse_header_value(lines, "subtotal")
    tax = _parse_header_value(lines, "tax")
    total = _parse_header_value(lines, "total")

    line_items = [
        item
        for index, line in enumerate(lines)
        if index != 0
        for item in [_parse_line_item(line)]
        if item
    ]

    if total is None:
        total = sum((item.line_total for item in line_items), Decimal("0"))

    return ReceiptNormalized(
        vendor_name=vendor_name,
        subtotal=subtotal,
        tax=tax,
        total=total,
        line_items=line_items,
    )
