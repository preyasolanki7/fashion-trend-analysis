"""Deterministic, dependency-free matching of curated brand names."""

import re

from config import KNOWN_BRANDS


def _brand_pattern(brand: str) -> re.Pattern:
    """Match a complete brand name, never a substring of another word."""
    escaped = re.escape(brand).replace(r"\ ", r"\s+")
    return re.compile(rf"(?<!\w){escaped}(?!\w)", re.IGNORECASE)


# Longest names first makes the output deterministic and easier to inspect.
BRAND_PATTERNS = tuple(
    (brand, _brand_pattern(brand))
    for brand in sorted(KNOWN_BRANDS, key=lambda value: (-len(value), value))
)


def extract_brand_mentions(text: str) -> list[str]:
    """Return curated brands that occur as complete names in *text*."""
    if not text:
        return []
    return [brand for brand, pattern in BRAND_PATTERNS if pattern.search(text)]
