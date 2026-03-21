# pipeline/outfit_engine.py
# Builds outfit recommendations derived from trend clusters
# Output: data/processed/outfits.json

import json
import os
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import DATA_PROCESSED

# ── Trend → outfit templates ──────────────────────────────────────
OUTFIT_TEMPLATES = {
    "Quiet Luxury": {
        "items":    ["Cashmere crewneck", "Wide-leg tailored trousers",
                     "Leather loafers", "Structured tote bag",
                     "Minimal gold jewellery"],
        "palette":  ["#F5F0E8", "#C8B89A", "#8B7355", "#4A3728"],
        "palette_names": ["ivory", "camel", "tan", "espresso"],
        "occasion": "Business-casual / weekend refined",
        "brands":   ["The Row", "COS", "Toteme", "Arket"],
        "notes":    "Keep palette tonal. Avoid logos. Prioritise fabric quality.",
    },
    "Power Dressing": {
        "items":    ["Sharp-shoulder blazer", "High-waist wide-leg trousers",
                     "Block heel or pointed-toe pump", "Silk blouse",
                     "Gold hardware belt"],
        "palette":  ["#1C1C1C", "#6B5B4E", "#D4C5B0", "#8B6914"],
        "palette_names": ["jet black", "warm brown", "bone", "gold"],
        "occasion": "Office / presentation / formal event",
        "brands":   ["COS", "Massimo Dutti", "Arket", "Theory"],
        "notes":    "Strong silhouette is key. One statement piece max.",
    },
    "Denim Revival": {
        "items":    ["Wide-leg or barrel-fit jeans", "Fitted white tank",
                     "Vintage denim jacket (tonal)", "White sneakers or mules",
                     "Small leather crossbody"],
        "palette":  ["#3B5BA5", "#7B9CCF", "#F5F5F0", "#C4A882"],
        "palette_names": ["indigo", "mid wash", "white", "tan"],
        "occasion": "Casual everyday / weekend",
        "brands":   ["Levi's", "Agolde", "Zara", "Mango"],
        "notes":    "Double denim works if washes are different. Keep top simple.",
    },
    "Utility Streetwear": {
        "items":    ["Cargo trousers or shorts", "Oversized graphic hoodie",
                     "Chunky sneakers", "Crossbody or sling bag",
                     "Baseball cap"],
        "palette":  ["#4A5240", "#2C2C2A", "#9B8E7E", "#C4A882"],
        "palette_names": ["olive", "black", "taupe", "sand"],
        "occasion": "Casual / streetwear / Gen Z daily",
        "brands":   ["Nike", "Adidas", "Carhartt", "Zara"],
        "notes":    "Proportion is everything — balance oversized top with tapered or fitted bottom.",
    },
    "Summer Romanticism": {
        "items":    ["Floral midi dress or skirt", "White cotton blouse",
                     "Strappy sandals or espadrilles", "Woven basket bag",
                     "Delicate layered necklaces"],
        "palette":  ["#F9E8D0", "#E8C5B0", "#D4A5A5", "#8B6B5B"],
        "palette_names": ["blush", "peach", "dusty rose", "terracotta"],
        "occasion": "Daytime / garden / brunch / weekend",
        "brands":   ["Reformation", "& Other Stories", "Anthropologie"],
        "notes":    "Mix florals with solid — avoid head-to-toe print.",
    },
    "Coastal Cool": {
        "items":    ["Linen wide-leg trousers", "Breton stripe top",
                     "Canvas sneakers or espadrilles", "Straw tote",
                     "Gold hoop earrings"],
        "palette":  ["#F8F4EC", "#C8D8E8", "#8BA5B5", "#3D5A6B"],
        "palette_names": ["cream", "sky blue", "slate", "navy"],
        "occasion": "Resort / holiday / coastal weekend",
        "brands":   ["Arket", "Sézane", "Mango", "& Other Stories"],
        "notes":    "Natural fabrics only. Keep accessories light and natural.",
    },
    "Leather & Edge": {
        "items":    ["Leather or faux-leather trousers", "Fitted black tee",
                     "Moto jacket", "Combat or ankle boots",
                     "Minimal silver jewellery"],
        "palette":  ["#1A1A1A", "#3D3D3D", "#8B7355", "#C4A882"],
        "palette_names": ["black", "charcoal", "tan leather", "camel"],
        "occasion": "Evening / concert / creative industry",
        "brands":   ["Zara", "ASOS", "AllSaints", "Weekday"],
        "notes":    "Balance tough pieces with something soft — a white tee or silk blouse.",
    },
    "Boho Revival": {
        "items":    ["Crochet or embroidered midi skirt", "Peasant blouse",
                     "Leather sandals with strap detail", "Fringe bag",
                     "Layered bracelets and rings"],
        "palette":  ["#C4956A", "#8B6340", "#D4B896", "#6B4C35"],
        "palette_names": ["terracotta", "rust", "sand", "chocolate"],
        "occasion": "Festival / weekend / casual summer",
        "brands":   ["Free People", "Anthropologie", "Zara"],
        "notes":    "Texture mixing is key. Avoid synthetic fabrics — linen and cotton only.",
    },
    "Y2K Nostalgia": {
        "items":    ["Low-rise cargo or micro skirt", "Fitted crop top",
                     "Platform shoes or chunky sneakers", "Mini shoulder bag",
                     "Butterfly clips or bandana"],
        "palette":  ["#E8B4BC", "#C4A0C8", "#A0B4D4", "#F0D4A8"],
        "palette_names": ["bubblegum", "lilac", "baby blue", "butter"],
        "occasion": "Party / festival / casual weekend",
        "brands":   ["ASOS", "Zara", "Urban Outfitters", "PrettyLittleThing"],
        "notes":    "One Y2K statement piece max. Ground with modern basics.",
    },
    "Sustainable Fashion": {
        "items":    ["Organic cotton wide-leg trousers", "Deadstock silk blouse",
                     "Recycled sole sneakers", "Upcycled leather tote",
                     "Vintage or secondhand statement piece"],
        "palette":  ["#E8E0D0", "#B4A88C", "#6B6050", "#3D3530"],
        "palette_names": ["natural", "warm sand", "bark", "dark earth"],
        "occasion": "Everyday / conscious dressing",
        "brands":   ["Patagonia", "Reformation", "Pangaia", "Everlane"],
        "notes":    "Provenance matters as much as aesthetics. Favour timeless silhouettes.",
    },
    "Dopamine Dressing": {
        "items":    ["Bold colour-block trousers", "Contrasting bright top",
                     "Statement heels or bright sneakers", "Mini structured bag",
                     "Oversized earrings"],
        "palette":  ["#E85D04", "#F48C06", "#FFBA08", "#3A86FF"],
        "palette_names": ["orange", "amber", "yellow", "electric blue"],
        "occasion": "Day out / social / creative events",
        "brands":   ["Staud", "Jacquemus", "Zara", "ASOS"],
        "notes":    "Pick one hero colour and build outward. Clashing is intentional.",
    },
    "Minimalist Chic": {
        "items":    ["Straight-leg tailored trousers", "Fitted white shirt",
                     "Pointed-toe flats or clean sneakers",
                     "Architectural tote or clutch", "Single delicate ring"],
        "palette":  ["#F5F5F5", "#E0E0E0", "#9E9E9E", "#212121"],
        "palette_names": ["white", "light grey", "mid grey", "black"],
        "occasion": "Office / gallery / minimal aesthetic daily",
        "brands":   ["COS", "Uniqlo", "The Row", "Toteme"],
        "notes":    "Fit is everything. Every piece must be perfectly proportioned.",
    },
}


def run_outfit_engine() -> list[dict]:
    print("\n=== Outfit Engine ===")

    # ── Load trend growth for ordering ────────────────────
    growth_path = os.path.join(DATA_PROCESSED, "trend_growth.json")
    if not os.path.exists(growth_path):
        print("trend_growth.json not found — run growth engine first.")
        return []

    with open(growth_path, encoding="utf-8") as f:
        growth_data = json.load(f)

    # ── Build outfit cards ────────────────────────────────
    outfits = []

    for trend in growth_data:
        name     = trend["trend_name"]
        template = OUTFIT_TEMPLATES.get(name)

        if not template:
            continue

        outfit = {
            "trend_name":   name,
            "status":       trend["status"],
            "growth_pct":   trend["growth_pct"],
            "share_pct":    trend["share_pct"],
            "items":        template["items"],
            "palette":      template["palette"],
            "palette_names":template["palette_names"],
            "occasion":     template["occasion"],
            "brands":       template["brands"],
            "notes":        template["notes"],
            "keywords":     trend.get("keywords", [])[:8],
        }
        outfits.append(outfit)
        print(f"  Built outfit for: {name} [{trend['status']}]")

    # Sort — emerging first, then by share
    status_order = {"Emerging": 0, "Stable": 1, "Declining": 2}
    outfits.sort(key=lambda x: (
        status_order.get(x["status"], 3),
        -x["share_pct"]
    ))

    # ── Save ──────────────────────────────────────────────
    out_path = os.path.join(DATA_PROCESSED, "outfits.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(outfits, f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(outfits)} outfit cards to {out_path}")
    return outfits


if __name__ == "__main__":
    run_outfit_engine()