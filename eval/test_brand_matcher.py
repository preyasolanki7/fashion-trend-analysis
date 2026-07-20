"""Fast regression checks for the brand matcher; run with Python directly."""

import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from pipeline.brand_matcher import extract_brand_mentions


def main():
    assert "COS" not in extract_brand_mentions("Cosmetics are popular this season.")
    assert "AG" not in extract_brand_mentions("A growing trend is visible.")
    assert "J.Crew" in extract_brand_mentions("J.Crew introduced a new collection.")
    assert "Louis Vuitton" in extract_brand_mentions("A Louis Vuitton trunk was displayed.")
    assert "Saint Laurent" in extract_brand_mentions("Saint Laurent was on the runway.")
    print("Brand matcher checks passed")


if __name__ == "__main__":
    main()
