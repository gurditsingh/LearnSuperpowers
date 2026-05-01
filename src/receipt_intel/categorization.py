from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_TAXONOMY_PATH = Path(__file__).with_name("seed_taxonomy.json")


@dataclass(frozen=True)
class CategorySuggestion:
    category: str
    subcategory: str
    confidence: float


def _load_taxonomy() -> dict[str, Any]:
    with _TAXONOMY_PATH.open("r", encoding="utf-8") as handle:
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
                if keyword.casefold() in haystack:
                    return CategorySuggestion(
                        category=category_name,
                        subcategory=subcategory["subcategory"],
                        confidence=float(subcategory.get("confidence", 0.7)),
                    )

    return CategorySuggestion(category="Other", subcategory="Uncategorized", confidence=0.40)
