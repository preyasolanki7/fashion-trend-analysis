# pipeline/trend_engine.py
# Assigns fashion trends using keyword scoring (primary) + BERTopic (secondary)
# This hybrid approach works reliably on small corpora (100-500 articles)
# Output: data/processed/trends.json + data/processed/articles_with_trends.json

import json
import os
import sys
import numpy as np
from collections import Counter, defaultdict

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import DATA_PROCESSED, EMBEDDING_MODEL, BERTOPIC_NR_TOPICS

# ── Trend signatures ──────────────────────────────────────────────
# Each trend has: required keywords (must match 1+), signal keywords
# (scored), and a weight multiplier
TREND_SIGNATURES = {
    "Quiet Luxury": {
        "required": ["cashmere", "tailored", "neutral", "minimal",
                     "understated", "refined", "monochrome", "muted",
                     "ivory", "beige", "cream", "clean", "subtle"],
        "signals":  ["linen", "silk", "structured", "pared", "tonal",
                     "sleek", "simple", "classic", "timeless", "soft",
                     "pale", "camel", "oatmeal", "sand", "stone"],
        "weight": 1.2,
    },
    "Power Dressing": {
        "required": ["blazer", "suit", "trouser", "shoulder", "lapel",
                     "workwear", "corporate", "office", "formal", "crisp"],
        "signals":  ["structured", "sharp", "button", "professional",
                     "tailored", "jacket", "wide", "pinstripe", "tweed",
                     "wool", "double", "breast", "fitted", "hem"],
        "weight": 1.1,
    },
    "Denim Revival": {
        "required": ["jean", "denim"],
        "signals":  ["wash", "indigo", "raw", "bootcut", "flare",
                     "straight", "wide", "barrel", "vintage", "faded",
                     "distressed", "light", "dark", "rinse", "double"],
        "weight": 1.1,
    },
    "Utility Streetwear": {
        "required": ["cargo", "hoodie", "oversized", "sneaker",
                     "streetwear", "urban", "puffer", "jogger",
                     "sweatshirt", "athletic", "sporty", "baggy"],
        "signals":  ["graphic", "loose", "cap", "street", "skate",
                     "skater", "bucket", "beanie", "track", "bomber",
                     "fleece", "zip", "drawstring", "nylon", "mesh"],
        "weight": 1.0,
    },
    "Summer Romanticism": {
        "required": ["floral", "ruffle", "sundress", "prairie",
                     "romantic", "feminine", "smock", "peasant",
                     "cottagecore", "whimsical", "delicate"],
        "signals":  ["midi", "cotton", "pastel", "airy", "soft",
                     "light", "flowing", "broderie", "anglaise",
                     "puff", "sleeve", "ditsy", "garden", "picnic"],
        "weight": 1.0,
    },
    "Coastal Cool": {
        "required": ["nautical", "resort", "coastal", "beach",
                     "mediterranean", "vacation", "sailor", "marina"],
        "signals":  ["stripe", "linen", "white", "blue", "canvas",
                     "espadrille", "breezy", "boat", "relaxed",
                     "basket", "wicker", "raffia", "sun", "sea"],
        "weight": 1.0,
    },
    "Leather & Edge": {
        "required": ["leather", "moto", "biker", "grunge", "punk",
                     "patent", "vinyl", "edgy", "hardware", "stud"],
        "signals":  ["black", "buckle", "chain", "dark", "rock",
                     "combat", "boot", "tough", "fierce", "bold",
                     "mesh", "sheer", "cut", "lace", "ripped"],
        "weight": 1.0,
    },
    "Boho Revival": {
        "required": ["boho", "bohemian", "fringe", "crochet",
                     "embroidery", "festival", "artisan", "ethnic",
                     "tassel", "woven", "handmade", "folk"],
        "signals":  ["earthy", "natural", "textured", "peasant",
                     "layered", "free", "spirit", "maxi", "print",
                     "patchwork", "mirror", "bead", "wrap", "tie"],
        "weight": 1.0,
    },
    "Y2K Nostalgia": {
        "required": ["y2k", "noughties", "millennium", "rhinestone",
                     "butterfly", "low rise", "micro", "velour",
                     "trucker", "bedazzle", "throwback"],
        "signals":  ["retro", "nostalgic", "vintage", "crop", "mini",
                     "metallic", "shiny", "glitter", "pink", "baby",
                     "logo", "bling", "juicy", "tracksuit", "halter"],
        "weight": 1.0,
    },
    "Sustainable Fashion": {
        "required": ["sustainable", "organic", "recycled", "ethical",
                     "conscious", "eco", "upcycled", "deadstock",
                     "circular", "slow fashion", "carbon"],
        "signals":  ["natural", "biodegradable", "fair", "trade",
                     "artisan", "handmade", "small", "batch", "linen",
                     "hemp", "tencel", "lyocell", "bamboo", "plant"],
        "weight": 1.1,
    },
    "Dopamine Dressing": {
        "required": ["bold", "vibrant", "bright", "colorful",
                     "colourful", "electric", "neon", "vivid",
                     "expressive", "playful", "joyful", "maximalist"],
        "signals":  ["orange", "yellow", "green", "pink", "red",
                     "purple", "cobalt", "fuchsia", "lime", "turquoise",
                     "statement", "print", "pattern", "mix", "clash"],
        "weight": 1.0,
    },
    "Minimalist Chic": {
        "required": ["minimalist", "minimalism", "pared", "architectural",
                     "geometric", "stark", "monochrome", "tonal",
                     "capsule", "uniform", "wardrobe"],
        "signals":  ["clean", "simple", "sleek", "modern", "precise",
                     "crisp", "white", "black", "grey", "neutral",
                     "straight", "line", "form", "shape", "cut"],
        "weight": 1.0,
    },
}


def score_article(article: dict) -> tuple[str, float]:
    """
    Score an article against all trend signatures.
    Uses title + keywords + text for matching.
    Returns (best_trend_name, score).
    """
    # Build a searchable text blob from the article
    text_blob = " ".join(filter(None, [
        article.get("title", "").lower(),
        " ".join(article.get("keywords", [])),
        article.get("text", "").lower()[:1000],
    ]))

    best_trend = None
    best_score = 0.0

    for trend_name, sig in TREND_SIGNATURES.items():
        score = 0.0

        # Required keywords — must hit at least one to qualify
        required_hits = sum(
            1 for kw in sig["required"]
            if kw in text_blob
        )
        if required_hits == 0:
            continue

        # Score = required hits * 3 + signal hits * 1, weighted
        signal_hits = sum(
            1 for kw in sig["signals"]
            if kw in text_blob
        )
        score = (required_hits * 3 + signal_hits) * sig["weight"]

        if score > best_score:
            best_score = score
            best_trend = trend_name

    return best_trend, round(best_score, 2)


def run_trend_engine() -> dict:
    """
    Main trend engine — hybrid keyword scoring + BERTopic.
    """
    print("\n=== Trend Engine ===")

    # ── Load articles ──────────────────────────────────────
    articles_path = os.path.join(DATA_PROCESSED, "cleaned_articles.json")
    if not os.path.exists(articles_path):
        print("cleaned_articles.json not found — run cleaner first.")
        return {}

    with open(articles_path, encoding="utf-8") as f:
        articles = json.load(f)
    print(f"Loaded {len(articles)} cleaned articles")

    # ── Step 1: Keyword scoring (primary assignment) ───────
    print("\nStep 1: Keyword-based trend scoring...")
    assigned   = 0
    unassigned = []

    for article in articles:
        trend_name, score = score_article(article)
        if trend_name and score >= 3.0:
            article["trend_name"] = trend_name
            article["trend_conf"] = score
            article["trend_method"] = "keyword"
            assigned += 1
        else:
            article["trend_name"] = None
            article["trend_conf"] = 0.0
            article["trend_method"] = "unassigned"
            unassigned.append(article)

    print(f"  Assigned by keyword scoring : {assigned}")
    print(f"  Unassigned (need BERTopic)  : {len(unassigned)}")

    # ── Step 2: BERTopic for unassigned articles ───────────
    if len(unassigned) >= 10:
        print(f"\nStep 2: Running BERTopic on {len(unassigned)} unassigned articles...")

        from sentence_transformers import SentenceTransformer
        from bertopic import BERTopic
        from umap import UMAP
        from hdbscan import HDBSCAN
        from sklearn.feature_extraction.text import CountVectorizer

        docs = []
        for a in unassigned:
            doc = " ".join(filter(None, [
                a.get("title", ""),
                " ".join(a.get("keywords", [])),
                a.get("text", "")[:300],
            ]))
            docs.append(doc)

        embedder   = SentenceTransformer(EMBEDDING_MODEL)
        embeddings = embedder.encode(docs, show_progress_bar=True, batch_size=32)

        umap_model = UMAP(
            n_neighbors=min(5, len(unassigned) - 1),
            n_components=3,
            min_dist=0.0,
            metric="cosine",
            random_state=42
        )
        hdbscan_model = HDBSCAN(
            min_cluster_size=3,
            min_samples=1,
            metric="euclidean",
            cluster_selection_method="eom",
            prediction_data=True
        )
        vectorizer = CountVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            min_df=2
        )
        topic_model = BERTopic(
            umap_model=umap_model,
            hdbscan_model=hdbscan_model,
            vectorizer_model=vectorizer,
            nr_topics="auto",
            top_n_words=10,
            verbose=False
        )

        topics, _ = topic_model.fit_transform(docs, embeddings)

        # Label BERTopic clusters using keyword scoring on top words
        topic_labels = {}
        for tid in set(topics):
            if tid == -1:
                continue
            words = topic_model.get_topic(tid)
            if not words:
                continue
            top_words = [w for w, _ in words[:10]]
            # Try to match top words to a signature
            best_t, best_s = None, 0.0
            for trend_name, sig in TREND_SIGNATURES.items():
                hits = sum(
                    1 for w in top_words
                    if w in sig["required"] or w in sig["signals"]
                )
                if hits > best_s:
                    best_s = hits
                    best_t = trend_name
            topic_labels[tid] = best_t if best_s > 0 else f"Trend Cluster {tid}"

        # Assign BERTopic labels back to articles
        for i, article in enumerate(unassigned):
            tid = topics[i]
            if tid != -1 and tid in topic_labels:
                article["trend_name"] = topic_labels[tid]
                article["trend_conf"] = 1.0
                article["trend_method"] = "bertopic"
            else:
                article["trend_name"] = "Uncategorised"
                article["trend_conf"] = 0.0
                article["trend_method"] = "outlier"

    else:
        print("Step 2: Skipped (fewer than 10 unassigned articles)")
        for article in unassigned:
            article["trend_name"] = "Uncategorised"
            article["trend_method"] = "outlier"

    # ── Step 3: Build trend summary ────────────────────────
    print("\nStep 3: Building trend summary...")

    trend_counts = Counter(
        a["trend_name"] for a in articles
        if a["trend_name"] not in (None, "Uncategorised")
    )
    total = sum(trend_counts.values())

    trends_output = []
    for trend_name, count in trend_counts.most_common():
        share = round((count / total) * 100, 1) if total > 0 else 0

        # Collect all keywords mentioned in articles for this trend
        trend_articles = [
            a for a in articles
            if a["trend_name"] == trend_name
        ]
        all_kws = []
        for a in trend_articles:
            all_kws.extend(a.get("keywords", []))
        top_kws = [kw for kw, _ in Counter(all_kws).most_common(15)]

        period_a = sum(1 for a in trend_articles if a.get("period") == "A")
        period_b = sum(1 for a in trend_articles if a.get("period") == "B")

        trends_output.append({
            "trend_name":     trend_name,
            "count":          count,
            "share_pct":      share,
            "keywords":       top_kws,
            "period_a_count": period_a,
            "period_b_count": period_b,
        })

    # ── Save ───────────────────────────────────────────────
    trends_path = os.path.join(DATA_PROCESSED, "trends.json")
    with open(trends_path, "w", encoding="utf-8") as f:
        json.dump(trends_output, f, indent=2, ensure_ascii=False)

    articles_out_path = os.path.join(DATA_PROCESSED, "articles_with_trends.json")
    with open(articles_out_path, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)

    # ── Print summary ──────────────────────────────────────
    print(f"\n── Trend Summary ────────────────────────")
    for t in trends_output:
        bar = "█" * int(t["share_pct"] / 2)
        print(f"  {t['trend_name']:<25} {t['share_pct']:>5}%  {bar}")

    uncategorised = sum(
        1 for a in articles if a["trend_name"] == "Uncategorised"
    )
    print(f"\n  Uncategorised: {uncategorised} articles")
    print(f"  Total trends detected: {len(trends_output)}")
    print(f"\nSaved to {trends_path}")
    print(f"Saved to {articles_out_path}")

    return {"trends": trends_output, "articles": articles}


if __name__ == "__main__":
    run_trend_engine()