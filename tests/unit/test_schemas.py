"""Schema tests for Task 1.

Step 2 verification note:
Run `.venv/bin/pytest tests/unit/test_schemas.py -v` in a clean worktree before
installing project dependencies. The initial red-state failure is a collection
error at `from pydantic import ValidationError` with:
`ModuleNotFoundError: No module named 'pydantic'`.
"""

from datetime import date, time
from decimal import Decimal

import pytest
from pydantic import ValidationError

from receipt_intel.schemas import (
    LineItemModel,
    ManualEntryModel,
    ReceiptNormalized,
)
from receipt_intel.config import DEFAULT_CURRENCY


def test_manual_entry_defaults_date_time_and_total():
    model = ManualEntryModel(
        vendor="Landlord",
        line_items=[
            LineItemModel(normalized_name="Rent", line_total=Decimal("1200.00")),
            LineItemModel(normalized_name="Parking", line_total=Decimal("50.00")),
        ],
    )
    assert isinstance(model.purchase_date, date)
    assert isinstance(model.purchase_time, time)
    assert model.total == Decimal("1250.00")


def test_manual_entry_preserves_explicit_total():
    model = ManualEntryModel(
        vendor="Landlord",
        line_items=[
            LineItemModel(normalized_name="Rent", line_total=Decimal("1200.00")),
            LineItemModel(normalized_name="Parking", line_total=Decimal("50.00")),
        ],
        total=Decimal("1300.00"),
    )
    assert model.total == Decimal("1300.00")


def test_receipt_normalized_requires_total():
    with pytest.raises(ValidationError):
        ReceiptNormalized(vendor_name="Store", line_items=[])


def test_receipt_normalized_defaults_currency_from_config():
    model = ReceiptNormalized(
        vendor_name="Store",
        line_items=[LineItemModel(normalized_name="Item", line_total=Decimal("10.00"))],
        total=Decimal("10.00"),
    )
    assert model.currency == DEFAULT_CURRENCY


def test_manual_entry_rejects_blank_vendor():
    with pytest.raises(ValidationError):
        ManualEntryModel(
            vendor="   ",
            line_items=[LineItemModel(normalized_name="Rent", line_total=Decimal("10.00"))],
        )


def test_manual_entry_requires_line_items():
    with pytest.raises(ValidationError):
        ManualEntryModel(vendor="Landlord", line_items=[])
