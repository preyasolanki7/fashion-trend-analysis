# pipeline/collectors/reddit_collector.py
# Fetches posts from fashion subreddits using PRAW (read-only, no key needed)
# Output: data/raw/reddit_articles.json

import praw
import prawcore
import json
import os
import hashlib
import time
from datetime import datetime
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from config import (
    REDDIT_SUBREDDITS, REDDIT_POST_LIMIT,
    REDDIT_TIME_FILTER, DATA_RAW
)


def get_reddit_client():
    """
    Read-only Reddit client using PRAW.
    Uses a script-type app with no login — public data only.
    """
    return praw.Reddit(
        client_id="app",
        client_secret="app",
        user_agent="fashion_intelligence:v1.0 (by /u/anonymous_researcher)",
    )


def fetch_subreddit(reddit, subreddit_name: str) -> list[dict]:
    """Fetch hot + top posts from one subreddit."""
    print(f"  Fetching r/{subreddit_name} ...", end=" ", flush=True)
    articles = []
    seen = set()

    try:
        subreddit = reddit.subreddit(subreddit_name)

        # Pull from both hot and top to get more variety
        sources = []
        try:
            sources += list(subreddit.hot(limit=REDDIT_POST_LIMIT // 2))
        except Exception:
            pass
        try:
            sources += list(subreddit.top(
                time_filter=REDDIT_TIME_FILTER,
                limit=REDDIT_POST_LIMIT // 2
            ))
        except Exception:
            pass

        for post in sources:
            if post.id in seen:
                continue
            seen.add(post.id)

            title  = post.title.strip()
            body   = post.selftext.strip() if post.selftext else ""
            text   = f"{title}. {body}".strip()

            # Skip posts that are too short to be useful
            if len(text) < 30:
                continue

            date = datetime.fromtimestamp(post.created_utc).strftime("%Y-%m-%d")
            uid  = hashlib.md5(post.id.encode()).hexdigest()[:12]

            articles.append({
                "id":         uid,
                "title":      title,
                "url":        f"https://reddit.com{post.permalink}",
                "source":     f"Reddit r/{subreddit_name}",
                "date":       date,
                "summary":    body[:500] if body else title,
                "tags":       [subreddit_name.lower()],
                "text":       text,
                "score":      post.score,
                "comments":   post.num_comments,
                "fetched_at": datetime.now().isoformat(),
            })

        print(f"OK — {len(articles)} posts", flush=True)

    except prawcore.exceptions.Redirect:
        print(f"SKIP — subreddit not found or private", flush=True)
    except prawcore.exceptions.Forbidden:
        print(f"SKIP — access forbidden", flush=True)
    except Exception as e:
        print(f"ERROR: {e}", flush=True)

    return articles


def run_reddit_collector() -> list[dict]:
    """Run all subreddits and save to data/raw/reddit_articles.json"""
    print("\n=== Reddit Collector ===")

    reddit    = get_reddit_client()
    all_posts = []
    seen_ids  = set()

    for sub in REDDIT_SUBREDDITS:
        posts = fetch_subreddit(reddit, sub)
        for p in posts:
            if p["id"] not in seen_ids:
                seen_ids.add(p["id"])
                all_posts.append(p)
        time.sleep(1.5)   # respect Reddit rate limits

    # Save
    os.makedirs(DATA_RAW, exist_ok=True)
    out_path = os.path.join(DATA_RAW, "reddit_articles.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_posts, f, indent=2, ensure_ascii=False)

    print(f"\nReddit collector done — {len(all_posts)} posts saved to {out_path}")
    return all_posts


if __name__ == "__main__":
    run_reddit_collector()