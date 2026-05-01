from receipt_intel.categorization import categorize_item


def test_vendor_keyword_maps_to_housing_rent():
    result = categorize_item(vendor="Landlord LLC", item_name="Monthly Rent")
    assert result.category == "Housing"
    assert result.subcategory == "Rent"
    assert result.confidence >= 0.7
