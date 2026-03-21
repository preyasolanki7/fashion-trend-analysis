# pipeline/collectors/scraper.py
# Takes article URLs from RSS collector and scrapes full article text.
# Output: enriches rss_articles.json with full text in data/raw/

import requests
import json
import os
import time
from bs4 import BeautifulSoup
from datetime import datetime
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from config import (
    DATA_RAW, SCRAPER_TIMEOUT, SCRAPER_DELAY,
    SCRAPER_MAX_ARTICLES, USER_AGENT
)


HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Connection": "keep-alive",
}

# Tags that usually contain main article content
CONTENT_TAGS = [
    "article", "main",
    {"class": ["article-body", "article__body", "post-body",
                "entry-content", "story-body", "content-body",
                "article-content", "post-content"]},
]


def extract_text(html: str, url: str) -> str:
    """
    Extract clean main article text from raw HTML.
    Strategy: try semantic tags first, fall back to <p> tags.
    """
    soup = BeautifulSoup(html, "lxml")

    # Remove noise elements
    for tag in soup(["script", "style", "nav", "header", "footer",
                      "aside", "figure", "figcaption", "iframe",
                      "noscript", "form", "button"]):
        tag.decompose()

    # Try to find the main content container
    content = None

    # 1. Try <article> tag
    content = soup.find("article")

    # 2. Try <main> tag
    if not content:
        content = soup.find("main")

    # 3. Try common class names
    if not content:
        for cls in ["article-body", "article__body", "post-body",
                    "entry-content", "story-body", "content-body",
                    "article-content", "post-content", "body-text"]:
            content = soup.find(attrs={"class": lambda c: c and cls in c})
            if content:
                break

    # 4. Fall back to all <p> tags
    if not content:
        paragraphs = soup.find_all("p")
        text = " ".join(p.get_text(" ", strip=True) for p in paragraphs)
    else:
        paragraphs = content.find_all("p")
        text = " ".join(p.get_text(" ", strip=True) for p in paragraphs)

    # Clean up whitespace
    import re
    text = re.sub(r"\s+", " ", text).strip()
    return text


def scrape_url(url: str) -> str:
    """Fetch one URL and return extracted text. Returns '' on failure."""
    try:
        resp = requests.get(
            url,
            headers=HEADERS,
            timeout=SCRAPER_TIMEOUT,
            allow_redirects=True
        )
        if resp.status_code != 200:
            return ""
        return extract_text(resp.text, url)
    except Exception:
        return ""


def run_scraper() -> list[dict]:
    """
    Load rss_articles.json, scrape full text for articles
    that don't have it yet, save back to disk.
    """
    print("\n=== Web Scraper ===")

    rss_path = os.path.join(DATA_RAW, "rss_articles.json")
    if not os.path.exists(rss_path):
        print("No rss_articles.json found — run RSS collector first.")
        return []

    with open(rss_path, encoding="utf-8") as f:
        articles = json.load(f)

    # Only scrape articles that have no text yet
    to_scrape = [a for a in articles if not a.get("text")]
    to_scrape  = to_scrape[:SCRAPER_MAX_ARTICLES]

    print(f"Scraping full text for {len(to_scrape)} articles...")

    scraped_count = 0
    for i, article in enumerate(to_scrape):
        print(f"  [{i+1}/{len(to_scrape)}] {article['source']} — {article['title'][:60]}...", end=" ")
        text = scrape_url(article["url"])

        if text and len(text) > 100:
            article["text"] = text
            scraped_count += 1
            print(f"OK ({len(text)} chars)")
        else:
            # Fall back to summary if scraping fails
            article["text"] = article.get("summary", "")
            print("used summary fallback")

        time.sleep(SCRAPER_DELAY)

    # Save enriched articles back
    with open(rss_path, "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)

    print(f"\nScraper done — enriched {scraped_count} articles with full text")
    return articles


if __name__ == "__main__":
    run_scraper()