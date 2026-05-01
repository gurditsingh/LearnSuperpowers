from __future__ import annotations

import json
import re
from dataclasses import dataclass
from importlib import resources
from typing import Any

_TAXONOMY_RESOURCE = resources.files("receipt_intel").joinpath("seed_taxonomy.json")


@dataclass(frozen=True)
class CategorySuggestion:
    category: str
    subcategory: str
    confidence: float


def _load_taxonomy() -> dict[str, Any]:
    with _TAXONOMY_RESOURCE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _normalize(text: str | None) -> str:
    return (text or "").casefold()


def categorize_item(vendor: str, item_name: str) -> CategorySuggestion:
    haystack = f"{_normalize(vendor)} {_normalize(item_name)}"
    taxonomy = _load_taxonomy()

    for category in taxonomy.get("categories", []):
        category_name = category["category"]
        for subcategory in category.get("subcategories", []):
            for keyword in subcategory.get("keywords", []):
                pattern = rf"\b{re.escape(keyword.casefold())}\b"
                if re.search(pattern, haystack):
                    return CategorySuggestion(
                        category=category_name,
                        subcategory=subcategory["subcategory"],
                        confidence=float(subcategory.get("confidence", 0.7)),
                    )

    return CategorySuggestion(category="Other", subcategory="Uncategorized", confidence=0.40)
