from datetime import date, time
from decimal import Decimal

import pytest
from pydantic import ValidationError

from receipt_intel.schemas import (
    LineItemModel,
    ManualEntryModel,
    ReceiptNormalized,
)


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


def test_receipt_normalized_requires_total():
    with pytest.raises(ValidationError):
        ReceiptNormalized(vendor_name="Store", line_items=[])
