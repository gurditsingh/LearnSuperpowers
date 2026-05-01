from __future__ import annotations

import re
from decimal import Decimal

from receipt_intel.schemas import LineItemModel, ReceiptNormalized

_MONEY_RE = re.compile(
    r"^\$?(?P<value>(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)$"
)
_SUMMARY_LABELS = {"subtotal", "tax", "total"}


def _parse_money(text: str) -> Decimal | None:
    match = _MONEY_RE.fullmatch(text.strip())
    if not match:
        return None
    return Decimal(match.group("value").replace(",", ""))


def _parse_header_value(lines: list[str], label: str) -> Decimal | None:
    for line in lines:
        stripped = line.strip()
        if not stripped.lower().startswith(label.lower()):
            continue

        remainder = stripped[len(label) :].lstrip()
        if remainder[:1] in {":", "-"}:
            remainder = remainder[1:].lstrip()

        value = _parse_money(remainder)
        if value is not None:
            return value
    return None


def _parse_line_item(line: str) -> LineItemModel | None:
    if "???" in line:
        return None
    parts = line.rsplit(" ", 1)
    if len(parts) != 2:
        return None
    name, amount_text = parts
    amount = _parse_money(amount_text)
    if amount is None:
        return None
    if not name.strip():
        return None
    summary_candidate = name.strip().rstrip(":").casefold()
    if summary_candidate in _SUMMARY_LABELS:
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
