# eval/make_annotation_sheet.py
# Samples 30 articles for manual brand-mention annotation.
# Predicted brands are deliberately left out of the sheet so
# annotation isn't anchored on the system's own output.
#
# IMPORTANT: extract_brand_mentions() (pipeline/cleaner.py) scans the
# FULL title+summary+text of each article, but cleaned_articles.json
# only stores the first 2000 chars of that combined text. This sheet
# rebuilds the full combined text from the raw source (rss/reddit
# articles) so annotators see everything the extractor actually sees —
# annotating against the truncated field undercounts true mentions and
# makes real matches look like false positives.
#
# Usage:
#   python3 eval/make_annotation_sheet.py
#
# Fill in the "gold_brands" column by hand (comma-separated brand
# names, exactly as they appear in the article), then run
# eval/score_brand_extraction.py.

import csv
import json
import os
import random
import sys

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from config import DATA_PROCESSED, DATA_RAW

SAMPLE_SIZE = 30
SEED = 42
MAX_CHARS = 20000  # sane cap for the rare outlier article; flagged if truncated
OUT_PATH = os.path.join(os.path.dirname(__file__), "annotation_sheet.csv")


def load_raw_by_id() -> dict:
    raw_by_id = {}
    for fname in ("rss_articles.json", "reddit_articles.json"):
        path = os.path.join(DATA_RAW, fname)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            for a in json.load(f):
                raw_by_id[a["id"]] = a
    return raw_by_id


def main():
    articles_path = os.path.join(DATA_PROCESSED, "cleaned_articles.json")
    with open(articles_path, encoding="utf-8") as f:
        articles = json.load(f)

    raw_by_id = load_raw_by_id()

    random.seed(SEED)
    sample = random.sample(articles, min(SAMPLE_SIZE, len(articles)))
    sample.sort(key=lambda a: a["id"])

    with open(OUT_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "title", "source", "date", "text", "truncated", "gold_brands"])
        for a in sample:
            raw = raw_by_id.get(a["id"])
            if raw is not None:
                full_text = " ".join(filter(None, [
                    raw.get("title", ""),
                    raw.get("summary", ""),
                    raw.get("text", ""),
                ]))
            else:
                full_text = a.get("text", "")  # fallback: truncated field

            truncated = "yes" if len(full_text) > MAX_CHARS else "no"
            writer.writerow([
                a["id"],
                a["title"],
                a["source"],
                a.get("date", ""),
                full_text[:MAX_CHARS],
                truncated,
                "",  # fill in by hand: comma-separated brand names
            ])

    print(f"Wrote {len(sample)} articles to {OUT_PATH}")
    print("Open it, read the 'text' column, and fill in 'gold_brands' "
          "(comma-separated) for each row.")
    print("Rows with truncated='yes' were cut at MAX_CHARS — treat their "
          "recall score as a lower bound only.")


if __name__ == "__main__":
    main()
