from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal

from receipt_intel.config import DEFAULT_CURRENCY
from pydantic import BaseModel, Field, field_validator, model_validator


class LineItemModel(BaseModel):
    raw_text: str | None = None
    normalized_name: str
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    line_total: Decimal


class ReceiptNormalized(BaseModel):
    vendor_name: str
    purchase_date: date | None = None
    purchase_time: time | None = None
    currency: str = DEFAULT_CURRENCY
    subtotal: Decimal | None = None
    tax: Decimal | None = None
    total: Decimal
    line_items: list[LineItemModel]


class ManualEntryModel(BaseModel):
    vendor: str = Field(min_length=1)
    purchase_date: date = Field(default_factory=date.today)
    purchase_time: time = Field(
        default_factory=lambda: datetime.now().time().replace(microsecond=0)
    )
    note: str | None = None
    line_items: list[LineItemModel]
    total: Decimal | None = None

    @field_validator("vendor")
    @classmethod
    def validate_vendor(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("vendor must not be empty")
        return normalized

    @model_validator(mode="after")
    def compute_total(self) -> "ManualEntryModel":
        if not self.line_items:
            raise ValueError("line_items must not be empty")
        if self.total is None:
            self.total = sum((item.line_total for item in self.line_items), Decimal("0"))
        return self
