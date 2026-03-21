# pipeline/insight_engine.py
# Auto-generates insight cards and strategic recommendations
# from trend growth + brand intelligence data
# Output: data/processed/insights.json

import json
import os
import sys
from collections import Counter

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import DATA_PROCESSED


def generate_insights(growth_data: list, brand_data: list) -> list[dict]:
    """Generate insight cards from trend and brand data."""
    insights = []

    # ── Trend-based insights ───────────────────────────────
    emerging  = [t for t in growth_data if t["status"] == "Emerging"]
    declining = [t for t in growth_data if t["status"] == "Declining"]
    stable    = [t for t in growth_data if t["status"] == "Stable"]

    # Fastest growing
    if emerging:
        top = emerging[0]
        insights.append({
            "type":     "emerging",
            "title":    f"{top['trend_name']} is the fastest-growing trend",
            "body":     f"Growing at +{top['growth_pct']}% — "
                        f"up from {top['period_a_share']}% to "
                        f"{top['period_b_share']}% media share.",
            "metric":   f"+{top['growth_pct']}%",
            "priority": "HIGH",
        })

    # Second emerging
    if len(emerging) > 1:
        t = emerging[1]
        insights.append({
            "type":     "emerging",
            "title":    f"{t['trend_name']} gaining momentum",
            "body":     f"+{t['growth_pct']}% growth this period. "
                        f"Currently {t['share_pct']}% of fashion media.",
            "metric":   f"+{t['growth_pct']}%",
            "priority": "HIGH",
        })

    # Dominant trend (highest share)
    all_trends_by_share = sorted(
        growth_data, key=lambda x: x["share_pct"], reverse=True
    )
    if all_trends_by_share:
        dom = all_trends_by_share[0]
        insights.append({
            "type":     "dominant",
            "title":    f"{dom['trend_name']} dominates fashion media",
            "body":     f"Holds {dom['share_pct']}% of all editorial coverage "
                        f"— the single largest trend cluster.",
            "metric":   f"{dom['share_pct']}%",
            "priority": "MEDIUM",
        })

    # Declining trends
    for t in declining[:2]:
        insights.append({
            "type":     "declining",
            "title":    f"{t['trend_name']} is losing momentum",
            "body":     f"Down {t['growth_pct']}% — editorial share dropping "
                        f"from {t['period_a_share']}% to {t['period_b_share']}%.",
            "metric":   f"{t['growth_pct']}%",
            "priority": "MEDIUM",
        })

    # Material shift insight — look for fabric keywords
    fabric_trends = {
        "linen": "natural fabrics",
        "cashmere": "luxury natural fibres",
        "denim": "denim",
        "leather": "leather goods",
        "silk": "silk and satin",
    }
    for trend in growth_data:
        kws = set(trend.get("keywords", []))
        for fabric, label in fabric_trends.items():
            if fabric in kws and trend["status"] == "Emerging":
                insights.append({
                    "type":     "material",
                    "title":    f"{label.capitalize()} surging in editorial",
                    "body":     f"'{fabric}' is a top keyword in the "
                                f"{trend['trend_name']} cluster (+{trend['growth_pct']}%).",
                    "metric":   fabric,
                    "priority": "LOW",
                })
                break

    # ── Brand-based insights ───────────────────────────────
    if brand_data:
        # Most mentioned brand
        top_brand = brand_data[0]
        insights.append({
            "type":     "brand",
            "title":    f"{top_brand['brand']} leads editorial coverage",
            "body":     f"{top_brand['total_mentions']} mentions — "
                        f"primarily in the {top_brand['dominant_trend']} space. "
                        f"Positioning: {top_brand['positioning']}.",
            "metric":   f"{top_brand['total_mentions']} mentions",
            "priority": "LOW",
        })

        # Brand with gap opportunity
        growing_trends = {t["trend_name"] for t in emerging}
        for brand in brand_data[:10]:
            dominated = set(brand["trend_spread"].keys())
            gaps = growing_trends - dominated
            if gaps:
                gap_trend = list(gaps)[0]
                insights.append({
                    "type":     "opportunity",
                    "title":    f"{brand['brand']} underexposed to {gap_trend}",
                    "body":     f"Currently focused on {brand['dominant_trend']}. "
                                f"{gap_trend} is an emerging opportunity (+{[t['growth_pct'] for t in emerging if t['trend_name']==gap_trend][0] if emerging else 0}%).",
                    "metric":   "Gap",
                    "priority": "MEDIUM",
                })
                break

    return insights


def generate_recommendations(
    growth_data: list,
    brand_data: list
) -> list[dict]:
    """Generate strategic action recommendations."""
    recs = []

    emerging  = [t for t in growth_data if t["status"] == "Emerging"]
    declining = [t for t in growth_data if t["status"] == "Declining"]

    for t in emerging:
        recs.append({
            "priority":  "HIGH",
            "action":    f"Invest in {t['trend_name']} collection expansion",
            "rationale": f"+{t['growth_pct']}% editorial growth signals "
                         f"rising consumer demand.",
            "horizon":   "Next 1–2 seasons",
            "trend":     t["trend_name"],
        })

    for t in declining:
        recs.append({
            "priority":  "MEDIUM",
            "action":    f"Phase down {t['trend_name']} SKU volume",
            "rationale": f"{t['growth_pct']}% drop in editorial share "
                         f"indicates softening demand.",
            "horizon":   "Immediate",
            "trend":     t["trend_name"],
        })

    # Top share trend — double down
    top_share = sorted(
        growth_data, key=lambda x: x["share_pct"], reverse=True
    )
    if top_share:
        t = top_share[0]
        recs.append({
            "priority":  "HIGH",
            "action":    f"Deepen editorial presence in {t['trend_name']}",
            "rationale": f"Dominates {t['share_pct']}% of media — "
                         f"highest brand visibility opportunity.",
            "horizon":   "Current season",
            "trend":     t["trend_name"],
        })

    # Brand-specific recs
    growing_trend_names = {t["trend_name"] for t in emerging}
    for brand in brand_data[:5]:
        gaps = growing_trend_names - set(brand["trend_spread"].keys())
        for gap in list(gaps)[:1]:
            recs.append({
                "priority":  "MEDIUM",
                "action":    f"Pilot {gap} capsule for {brand['brand']}",
                "rationale": f"{brand['brand']} currently absent from "
                             f"this growing trend cluster.",
                "horizon":   "Next season",
                "trend":     gap,
            })

    # Sort HIGH first
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    recs.sort(key=lambda x: order.get(x["priority"], 3))

    return recs


def run_insight_engine() -> dict:
    print("\n=== Insight Engine ===")

    # ── Load data ──────────────────────────────────────────
    growth_path = os.path.join(DATA_PROCESSED, "trend_growth.json")
    brand_path  = os.path.join(DATA_PROCESSED, "brand_intelligence.json")

    if not os.path.exists(growth_path):
        print("trend_growth.json not found — run growth engine first.")
        return {}

    with open(growth_path, encoding="utf-8") as f:
        growth_data = json.load(f)

    brand_data = []
    if os.path.exists(brand_path):
        with open(brand_path, encoding="utf-8") as f:
            brand_data = json.load(f)

    print(f"Loaded {len(growth_data)} trends, {len(brand_data)} brands")

    # ── Generate ───────────────────────────────────────────
    insights = generate_insights(growth_data, brand_data)
    recs     = generate_recommendations(growth_data, brand_data)

    print(f"\nGenerated {len(insights)} insight cards")
    print(f"Generated {len(recs)} strategic recommendations")

    # ── Print preview ──────────────────────────────────────
    print("\n── Insight Cards ────────────────────────")
    for ins in insights:
        icon = {"emerging":"↑","declining":"↓","dominant":"●",
                "brand":"◆","material":"◈","opportunity":"→"}.get(ins["type"],"·")
        print(f"  {icon} [{ins['priority']}] {ins['title']}")
        print(f"      {ins['body'][:80]}...")

    print("\n── Strategic Recommendations ────────────")
    for rec in recs[:5]:
        print(f"  [{rec['priority']}] {rec['action']}")
        print(f"      {rec['rationale']}")
        print(f"      Timeline: {rec['horizon']}")

    # ── Save ───────────────────────────────────────────────
    output = {
        "insights":        insights,
        "recommendations": recs,
    }
    out_path = os.path.join(DATA_PROCESSED, "insights.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\nSaved to {out_path}")
    return output


if __name__ == "__main__":
    run_insight_engine()