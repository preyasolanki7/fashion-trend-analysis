# pipeline/growth_engine.py
# Calculates trend growth by comparing Period A vs Period B article counts
# Output: data/processed/trend_growth.json

import json
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import (
    DATA_PROCESSED,
    GROWTH_EMERGING_THRESHOLD,
    GROWTH_DECLINING_THRESHOLD
)


def calculate_growth(period_a: int, period_b: int) -> float:
    """
    growth % = ((B - A) / (A + epsilon)) * 100
    Epsilon prevents division by zero when A = 0.
    """
    return round(((period_b - period_a) / (period_a + 0.5)) * 100, 1)


def classify_status(growth_pct: float) -> str:
    if growth_pct >= GROWTH_EMERGING_THRESHOLD:
        return "Emerging"
    elif growth_pct <= GROWTH_DECLINING_THRESHOLD:
        return "Declining"
    else:
        return "Stable"


def run_growth_engine() -> list[dict]:
    print("\n=== Growth Engine ===")

    # ── Load trends ────────────────────────────────────────
    trends_path = os.path.join(DATA_PROCESSED, "trends.json")
    if not os.path.exists(trends_path):
        print("trends.json not found — run trend engine first.")
        return []

    with open(trends_path, encoding="utf-8") as f:
        trends = json.load(f)

    # ── Load articles to get period totals ─────────────────
    articles_path = os.path.join(DATA_PROCESSED, "articles_with_trends.json")
    with open(articles_path, encoding="utf-8") as f:
        articles = json.load(f)

    total_a = sum(1 for a in articles if a.get("period") == "A")
    total_b = sum(1 for a in articles if a.get("period") == "B")

    print(f"Period A articles : {total_a}")
    print(f"Period B articles : {total_b}")
    print(f"Processing {len(trends)} trends...\n")

    growth_data = []

    for trend in trends:
        name      = trend["trend_name"]
        a_count   = trend["period_a_count"]
        b_count   = trend["period_b_count"]

        # Normalise by total articles in each period
        # This corrects for the fact that period B has more articles
        a_share = (a_count / total_a * 100) if total_a > 0 else 0
        b_share = (b_count / total_b * 100) if total_b > 0 else 0

        growth_pct = calculate_growth(a_share, b_share)
        status     = classify_status(growth_pct)

        entry = {
            "trend_name":    name,
            "period_a_count": a_count,
            "period_b_count": b_count,
            "period_a_share": round(a_share, 2),
            "period_b_share": round(b_share, 2),
            "growth_pct":    growth_pct,
            "status":        status,
            "share_pct":     trend["share_pct"],
            "keywords":      trend["keywords"],
        }
        growth_data.append(entry)

        # Print with colour indicators
        arrow = "↑" if growth_pct > 0 else "↓" if growth_pct < 0 else "→"
        print(
            f"  {name:<25} "
            f"A:{a_count:>3}  B:{b_count:>3}  "
            f"Growth: {arrow}{abs(growth_pct):>5.1f}%  "
            f"[{status}]"
        )

    # Sort by growth descending
    growth_data.sort(key=lambda x: x["growth_pct"], reverse=True)

    # ── Save ───────────────────────────────────────────────
    out_path = os.path.join(DATA_PROCESSED, "trend_growth.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(growth_data, f, indent=2, ensure_ascii=False)

    # ── Summary ────────────────────────────────────────────
    emerging  = [t for t in growth_data if t["status"] == "Emerging"]
    stable    = [t for t in growth_data if t["status"] == "Stable"]
    declining = [t for t in growth_data if t["status"] == "Declining"]

    print(f"\n── Growth Summary ───────────────────────")
    print(f"  Emerging  : {len(emerging)}  trends")
    print(f"  Stable    : {len(stable)}  trends")
    print(f"  Declining : {len(declining)} trends")
    print(f"\n  Top emerging trends:")
    for t in emerging[:3]:
        print(f"    ↑ {t['trend_name']} (+{t['growth_pct']}%)")
    if declining:
        print(f"\n  Declining trends:")
        for t in declining:
            print(f"    ↓ {t['trend_name']} ({t['growth_pct']}%)")

    print(f"\nSaved to {out_path}")
    return growth_data


if __name__ == "__main__":
    run_growth_engine()