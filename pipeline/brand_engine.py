# pipeline/brand_engine.py
# Extracts brand mentions from articles and maps brands to trends
# Output: data/processed/brand_intelligence.json

import json
import os
import sys
from collections import Counter, defaultdict

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import DATA_PROCESSED, KNOWN_BRANDS


def classify_positioning(trend_counts: Counter) -> str:
    """Classify brand positioning based on dominant trends."""
    if not trend_counts:
        return "Unknown"

    top_trend = trend_counts.most_common(1)[0][0]

    premium_trends = {
        "Quiet Luxury", "Power Dressing", "Minimalist Chic",
        "Sustainable Fashion", "Coastal Cool"
    }
    street_trends = {
        "Utility Streetwear", "Y2K Nostalgia", "Dopamine Dressing"
    }
    lifestyle_trends = {
        "Summer Romanticism", "Boho Revival", "Coastal Cool"
    }

    if top_trend in premium_trends:
        return "Premium / Elevated"
    elif top_trend in street_trends:
        return "Youth / Street"
    elif top_trend in lifestyle_trends:
        return "Lifestyle / Accessible"
    else:
        return "Accessible Contemporary"


def run_brand_engine() -> list[dict]:
    print("\n=== Brand Intelligence Engine ===")

    # ── Load articles ──────────────────────────────────────
    articles_path = os.path.join(DATA_PROCESSED, "articles_with_trends.json")
    if not os.path.exists(articles_path):
        print("articles_with_trends.json not found — run trend engine first.")
        return []

    with open(articles_path, encoding="utf-8") as f:
        articles = json.load(f)

    print(f"Loaded {len(articles)} articles")

    # ── Extract brand mentions ─────────────────────────────
    brand_trend_map   = defaultdict(Counter)  # brand → {trend: count}
    brand_article_map = defaultdict(list)     # brand → [article titles]
    brand_period_map  = defaultdict(Counter)  # brand → {A: n, B: n}

    for article in articles:
        brands      = article.get("brands", [])
        trend_name  = article.get("trend_name", "Uncategorised")
        period      = article.get("period", "A")
        title       = article.get("title", "")

        for brand in brands:
            if trend_name and trend_name != "Uncategorised":
                brand_trend_map[brand][trend_name] += 1
            brand_article_map[brand].append(title[:60])
            brand_period_map[brand][period] += 1

    print(f"Brands detected: {len(brand_trend_map)}")

    # ── Build brand profiles ───────────────────────────────
    brand_profiles = []

    for brand in sorted(brand_trend_map.keys()):
        trend_counts  = brand_trend_map[brand]
        total_mentions = sum(trend_counts.values())

        if total_mentions == 0:
            continue

        dominant_trend = trend_counts.most_common(1)[0][0]
        positioning    = classify_positioning(trend_counts)

        # Trend spread as percentages
        trend_spread = {
            trend: round((count / total_mentions) * 100, 1)
            for trend, count in trend_counts.most_common()
        }

        # Growth signal — is brand more in B than A?
        a_count     = brand_period_map[brand].get("A", 0)
        b_count     = brand_period_map[brand].get("B", 0)
        total_ab    = a_count + b_count
        momentum    = "Growing" if b_count > a_count else (
                      "Declining" if b_count < a_count else "Stable"
                     )

        profile = {
            "brand":           brand,
            "total_mentions":  total_mentions,
            "dominant_trend":  dominant_trend,
            "positioning":     positioning,
            "trend_spread":    trend_spread,
            "period_a":        a_count,
            "period_b":        b_count,
            "momentum":        momentum,
            "sample_articles": brand_article_map[brand][:5],
        }
        brand_profiles.append(profile)

        print(
            f"  {brand:<20} "
            f"mentions:{total_mentions:>3}  "
            f"dominant: {dominant_trend:<25} "
            f"[{positioning}]  {momentum}"
        )

    # Sort by total mentions
    brand_profiles.sort(key=lambda x: x["total_mentions"], reverse=True)

    # ── Save ───────────────────────────────────────────────
    out_path = os.path.join(DATA_PROCESSED, "brand_intelligence.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(brand_profiles, f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(brand_profiles)} brand profiles to {out_path}")
    return brand_profiles


if __name__ == "__main__":
    run_brand_engine()