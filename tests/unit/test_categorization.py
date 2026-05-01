import pytest

from receipt_intel.categorization import categorize_item


def test_vendor_keyword_maps_to_housing_rent():
    result = categorize_item(vendor="Landlord LLC", item_name="Monthly Rent")
    assert result.category == "Housing"
    assert result.subcategory == "Rent"
    assert result.confidence >= 0.7


def test_unmatched_item_falls_back_to_other():
    result = categorize_item(vendor="Corner Market", item_name="Coffee Filters")
    assert result.category == "Other"
    assert result.subcategory == "Uncategorized"
    assert result.confidence == pytest.approx(0.40)


def test_release_does_not_match_lease_keyword():
    result = categorize_item(vendor="Acme Office", item_name="Release Party")
    assert result.category == "Other"
    assert result.subcategory == "Uncategorized"
    assert result.confidence == pytest.approx(0.40)
