# pipeline/collectors/rss_collector.py
# Fetches articles from RSS feeds defined in config.py
# Output: data/raw/rss_articles.json

import feedparser
import requests
import json
import os
import time
import hashlib
from datetime import datetime
from email.utils import parsedate_to_datetime
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from config import RSS_FEEDS, DATA_RAW, SCRAPER_TIMEOUT, USER_AGENT


def parse_date(entry) -> str:
    """Try every date field feedparser might populate."""
    for field in ("published", "updated", "created"):
        raw = entry.get(field)
        if raw:
            try:
                return parsedate_to_datetime(raw).strftime("%Y-%m-%d")
            except Exception:
                pass
    # feedparser also gives a parsed tuple
    for field in ("published_parsed", "updated_parsed"):
        parsed = entry.get(field)
        if parsed:
            try:
                return datetime(*parsed[:6]).strftime("%Y-%m-%d")
            except Exception:
                pass
    return datetime.today().strftime("%Y-%m-%d")


def clean_html(raw: str) -> str:
    """Strip HTML tags from summary/content fields."""
    import re
    raw = re.sub(r"<[^>]+>", " ", raw)
    raw = re.sub(r"\s+", " ", raw)
    return raw.strip()


def fetch_feed(source_name: str, feed_url: str) -> list[dict]:
    """Fetch and parse one RSS feed. Returns list of article dicts."""
    print(f"  Fetching RSS: {source_name} ...", end=" ")
    articles = []

    try:
        # feedparser handles the HTTP request itself
        feed = feedparser.parse(
            feed_url,
            request_headers={"User-Agent": USER_AGENT}
        )

        if feed.bozo and not feed.entries:
            print(f"FAILED (parse error: {feed.bozo_exception})")
            return []

        for entry in feed.entries:
            # ── Extract fields ──────────────────────────────
            title   = entry.get("title", "").strip()
            link    = entry.get("link", "").strip()
            date    = parse_date(entry)

            # Summary — try multiple fields
            summary = ""
            for field in ("summary", "description", "content"):
                val = entry.get(field)
                if val:
                    if isinstance(val, list):
                        val = val[0].get("value", "")
                    summary = clean_html(str(val))
                    break

            # Tags / categories
            tags = []
            for tag in entry.get("tags", []):
                t = tag.get("term", "").strip()
                if t:
                    tags.append(t.lower())

            if not title or not link:
                continue

            # Stable unique ID from URL
            uid = hashlib.md5(link.encode()).hexdigest()[:12]

            articles.append({
                "id":      uid,
                "title":   title,
                "url":     link,
                "source":  source_name,
                "date":    date,
                "summary": summary,
                "tags":    tags,
                "text":    "",   # filled in by scraper later
                "fetched_at": datetime.now().isoformat(),
            })

        print(f"OK — {len(articles)} articles")

    except Exception as e:
        print(f"ERROR: {e}")

    return articles


def run_rss_collector() -> list[dict]:
    """Run all RSS feeds and save to data/raw/rss_articles.json"""
    print("\n=== RSS Collector ===")
    all_articles = []
    seen_ids = set()

    for source, url in RSS_FEEDS.items():
        articles = fetch_feed(source, url)
        for a in articles:
            if a["id"] not in seen_ids:
                seen_ids.add(a["id"])
                all_articles.append(a)
        time.sleep(0.5)   # small delay between feeds

    # Save
    os.makedirs(DATA_RAW, exist_ok=True)
    out_path = os.path.join(DATA_RAW, "rss_articles.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_articles, f, indent=2, ensure_ascii=False)

    print(f"\nRSS collector done — {len(all_articles)} articles saved to {out_path}")
    return all_articles


if __name__ == "__main__":
    run_rss_collector()