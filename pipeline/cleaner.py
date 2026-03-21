# pipeline/cleaner.py
# Loads raw articles, runs spaCy NLP, extracts clean fashion keywords,
# tags time periods, and saves to data/processed/cleaned_articles.json

import json
import os
import re
import sys
from collections import Counter
from datetime import datetime

import spacy
import nltk
from nltk.corpus import stopwords

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import (
    DATA_RAW, DATA_PROCESSED, SPACY_MODEL,
    FASHION_STOPWORDS, MIN_KEYWORD_LENGTH,
    MIN_KEYWORD_FREQ, MAX_KEYWORDS, KNOWN_BRANDS
)

# ── Load models once at module level ──────────────────────────────
print("Loading spaCy model...", end=" ", flush=True)
nlp = spacy.load(SPACY_MODEL)
print("OK")

try:
    NLTK_STOPWORDS = set(stopwords.words("english"))
except LookupError:
    nltk.download("stopwords")
    NLTK_STOPWORDS = set(stopwords.words("english"))

# Combined stopword set
ALL_STOPWORDS = NLTK_STOPWORDS | FASHION_STOPWORDS | {
    "said", "says", "say", "told", "tell", "tells",
    "according", "also", "including", "via", "like",
    "get", "got", "getting", "make", "making", "made",
    "take", "taking", "taken", "come", "coming", "came",
    "know", "known", "goes", "going", "gone", "went",
    "think", "thought", "feel", "felt", "feeling",
    "want", "wanted", "need", "needed", "needs",
    "year", "years", "month", "months", "week", "weeks",
    "time", "times", "way", "ways", "thing", "things",
    "people", "person", "women", "woman", "men", "man",
    "photo", "image", "photos", "images", "video",
    "read", "reading", "click", "subscribe", "newsletter",
}

# Fashion-specific terms we ALWAYS keep even if short
FASHION_WHITELIST = {
    "silk", "wool", "lace", "linen", "denim", "knit", "midi",
    "maxi", "mini", "crop", "boot", "heel", "pump", "mule",
    "slip", "wrap", "cape", "vest", "coat", "suit", "gown",
    "belt", "bag", "tote", "clutch", "sling", "hoop", "cuff",
    "trim", "pleat", "tuck", "seam", "dart", "gore", "bias",
    "boxy", "slim", "wide", "flare", "straight", "fitted",
    "sheer", "opaque", "matte", "satin", "velvet", "tweed",
    "plaid", "check", "stripe", "floral", "print", "solid",
    "ruche", "drape", "layer", "tonal", "mono", "bold",
}

# POS tags we accept for keywords
VALID_POS = {"NOUN", "ADJ", "PROPN"}


def clean_text(text: str) -> str:
    """Basic text cleaning before NLP."""
    text = re.sub(r"http\S+", "", text)           # remove URLs
    text = re.sub(r"[^\w\s\-]", " ", text)        # remove special chars
    text = re.sub(r"\s+", " ", text)              # collapse whitespace
    return text.strip().lower()


def extract_keywords(text: str) -> list[str]:
    """
    Run spaCy on text and extract meaningful fashion keywords.
    Returns a list of clean keyword strings.
    """
    if not text or len(text) < 20:
        return []

    cleaned = clean_text(text)
    # Truncate to 50k chars — spaCy limit
    doc = nlp(cleaned[:50000])

    keywords = []
    for token in doc:
        word = token.lemma_.strip().lower()

        # ── Filters ──────────────────────────────────────────
        # Must be valid POS
        if token.pos_ not in VALID_POS:
            continue
        # Must not be a stopword
        if word in ALL_STOPWORDS:
            continue
        # Must not be numeric
        if token.is_digit or token.like_num:
            continue
        # Must not be punctuation or space
        if token.is_punct or token.is_space:
            continue
        # Length filter — but whitelist overrides
        if len(word) < MIN_KEYWORD_LENGTH and word not in FASHION_WHITELIST:
            continue
        # Must be mostly alphabetic
        if not re.match(r"^[a-z][a-z\-]+$", word):
            continue

        keywords.append(word)

    # Also extract noun chunks (multi-word phrases)
    for chunk in doc.noun_chunks:
        phrase = chunk.lemma_.strip().lower()
        phrase = re.sub(r"\s+", " ", phrase)
        words  = phrase.split()
        # Keep 2-word fashion phrases
        if len(words) == 2:
            if not any(w in ALL_STOPWORDS for w in words):
                if re.match(r"^[a-z][a-z\s\-]+$", phrase):
                    keywords.append(phrase)

    return keywords


def assign_time_period(date_str: str, median_date: str) -> str:
    """
    Split corpus into period A (older) and period B (newer)
    using the median publish date as the boundary.
    """
    try:
        article_date = datetime.strptime(date_str, "%Y-%m-%d")
        median       = datetime.strptime(median_date, "%Y-%m-%d")
        return "B" if article_date >= median else "A"
    except Exception:
        return "A"


def extract_brand_mentions(text: str) -> list[str]:
    """Quick brand scan — check for known brands in text."""
    text_lower = text.lower()
    found = []
    for brand in KNOWN_BRANDS:
        if brand.lower() in text_lower:
            found.append(brand)
    return found


def get_median_date(articles: list[dict]) -> str:
    """Calculate median publish date across all articles."""
    dates = []
    for a in articles:
        try:
            dates.append(datetime.strptime(a["date"], "%Y-%m-%d"))
        except Exception:
            pass
    if not dates:
        return datetime.today().strftime("%Y-%m-%d")
    dates.sort()
    median = dates[len(dates) // 2]
    return median.strftime("%Y-%m-%d")


def run_cleaner() -> list[dict]:
    """
    Main cleaner function.
    Loads raw articles → extracts keywords → assigns periods → saves.
    """
    print("\n=== Cleaner / NLP Processor ===")

    # ── Load all raw data ──────────────────────────────────
    all_articles = []

    rss_path = os.path.join(DATA_RAW, "rss_articles.json")
    if os.path.exists(rss_path):
        with open(rss_path, encoding="utf-8") as f:
            rss = json.load(f)
        all_articles.extend(rss)
        print(f"Loaded {len(rss)} RSS articles")

    reddit_path = os.path.join(DATA_RAW, "reddit_articles.json")
    if os.path.exists(reddit_path):
        with open(reddit_path, encoding="utf-8") as f:
            reddit = json.load(f)
        all_articles.extend(reddit)
        print(f"Loaded {len(reddit)} Reddit posts")

    if not all_articles:
        print("No articles found. Run collectors first.")
        return []
    
    # ── Fashion relevance filter ───────────────────────────
    # Keep only articles that contain at least one core fashion term
    FASHION_CORE_TERMS = {
        "dress", "jacket", "coat", "trouser", "jean", "denim",
        "skirt", "blouse", "shirt", "sweater", "knitwear", "blazer",
        "shoe", "boot", "heel", "sneaker", "sandal", "loafer",
        "bag", "handbag", "tote", "accessory", "jewellery", "jewelry",
        "fabric", "linen", "silk", "cotton", "wool", "cashmere",
        "leather", "velvet", "satin", "tweed", "chiffon",
        "collection", "runway", "outfit", "wardrobe", "capsule",
        "tailored", "oversized", "fitted", "vintage", "streetwear",
        "sustainable", "luxury", "minimalist", "boho", "aesthetic",
    }

    fashion_articles = []
    for a in all_articles:
        combined = (
            a.get("title", "") + " " +
            a.get("summary", "") + " " +
            a.get("text", "")
        ).lower()
        if any(term in combined for term in FASHION_CORE_TERMS):
            fashion_articles.append(a)

    print(f"After fashion filter: {len(fashion_articles)} / {len(all_articles)} articles kept")
    all_articles = fashion_articles

    print(f"Total articles to process: {len(all_articles)}")

    # ── Calculate median date for period splitting ─────────
    median_date = get_median_date(all_articles)
    print(f"Median date (period split): {median_date}")

    # ── Process each article ───────────────────────────────
    processed = []
    global_keyword_freq = Counter()

    for i, article in enumerate(all_articles):
        print(f"  Processing [{i+1}/{len(all_articles)}] {article['title'][:55]}...",
              end="\r", flush=True)

        # Combine title + summary + full text for maximum signal
        combined_text = " ".join(filter(None, [
            article.get("title", ""),
            article.get("summary", ""),
            article.get("text", ""),
        ]))

        keywords = extract_keywords(combined_text)
        global_keyword_freq.update(keywords)

        brands = extract_brand_mentions(combined_text)
        period = assign_time_period(article.get("date", ""), median_date)

        processed.append({
            "id":       article["id"],
            "title":    article["title"],
            "url":      article["url"],
            "source":   article["source"],
            "date":     article.get("date", ""),
            "period":   period,       # "A" or "B"
            "keywords": keywords,
            "brands":   brands,
            "text":     combined_text[:2000],   # keep first 2k chars
            "tags":     article.get("tags", []),
        })

    print(f"\nProcessed {len(processed)} articles")

    # ── Filter keywords by global frequency ───────────────
    # Remove keywords that appear in only 1-2 articles (noise)
    valid_keywords = {
        kw for kw, freq in global_keyword_freq.items()
        if freq >= MIN_KEYWORD_FREQ or kw in FASHION_WHITELIST
    }
    print(f"Valid keywords after frequency filter: {len(valid_keywords)}")

    # Apply frequency filter to each article's keyword list
    for article in processed:
        article["keywords"] = [
            kw for kw in article["keywords"]
            if kw in valid_keywords
        ]
        # Keep top N most common keywords per article
        kw_counts = Counter(article["keywords"])
        article["keywords"] = [kw for kw, _ in kw_counts.most_common(MAX_KEYWORDS)]

    # ── Global top keywords summary ────────────────────────
    top_keywords = [
        {"keyword": kw, "frequency": freq}
        for kw, freq in global_keyword_freq.most_common(100)
        if kw in valid_keywords
    ]

    # ── Save processed articles ────────────────────────────
    os.makedirs(DATA_PROCESSED, exist_ok=True)

    articles_path = os.path.join(DATA_PROCESSED, "cleaned_articles.json")
    with open(articles_path, "w", encoding="utf-8") as f:
        json.dump(processed, f, indent=2, ensure_ascii=False)

    keywords_path = os.path.join(DATA_PROCESSED, "top_keywords.json")
    with open(keywords_path, "w", encoding="utf-8") as f:
        json.dump(top_keywords, f, indent=2, ensure_ascii=False)

    # ── Print summary ──────────────────────────────────────
    period_a = sum(1 for a in processed if a["period"] == "A")
    period_b = sum(1 for a in processed if a["period"] == "B")
    avg_kw   = sum(len(a["keywords"]) for a in processed) / max(len(processed), 1)

    print(f"\n── Summary ──────────────────────────────")
    print(f"  Total articles processed : {len(processed)}")
    print(f"  Period A (older)         : {period_a} articles")
    print(f"  Period B (newer)         : {period_b} articles")
    print(f"  Avg keywords per article : {avg_kw:.1f}")
    print(f"  Top 10 keywords          :")
    for kw in top_keywords[:10]:
        print(f"    {kw['keyword']:<25} {kw['frequency']} mentions")
    print(f"\nSaved to {articles_path}")
    print(f"Saved to {keywords_path}")

    return processed


if __name__ == "__main__":
    run_cleaner()