# eval/score_brand_extraction.py
# Scores pipeline.cleaner.extract_brand_mentions() against a manually
# annotated gold set (eval/gold_annotations.json) and reports precision /
# recall / F1. The CSV remains the editable template for making a new sample.
#
# Usage:
#   python3 eval/score_brand_extraction.py

import json
import os
import sys
from collections import Counter

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from config import DATA_PROCESSED, KNOWN_BRANDS

SHEET_PATH = os.path.join(os.path.dirname(__file__), "annotation_sheet.csv")
GOLD_PATH = os.path.join(os.path.dirname(__file__), "gold_annotations.json")


def norm(s: str) -> str:
    return s.strip().lower()


def main():
    if not os.path.exists(GOLD_PATH):
        print(f"{GOLD_PATH} not found — create or restore the gold annotations first.")
        return

    articles_path = os.path.join(DATA_PROCESSED, "cleaned_articles.json")
    with open(articles_path, encoding="utf-8") as f:
        articles = {a["id"]: a for a in json.load(f)}

    known_brands_norm = {norm(b) for b in KNOWN_BRANDS}

    with open(GOLD_PATH, encoding="utf-8") as f:
        gold_by_id = json.load(f)["annotations"]

    total_tp = total_fp = total_fn = 0
    oov_misses = Counter()          # gold brands the dictionary can never catch
    matching_misses = Counter()     # gold brands in KNOWN_BRANDS but not extracted
    false_positives = Counter()     # predicted brands the annotator rejected
    per_article = []

    for aid, gold_values in gold_by_id.items():
        article = articles.get(aid)
        if article is None:
            print(f"WARNING: article id {aid} not found in cleaned_articles.json, skipping")
            continue

        gold = {norm(b) for b in gold_values}
        predicted = {norm(b) for b in article.get("brands", [])}

        tp = gold & predicted
        fp = predicted - gold
        fn = gold - predicted

        total_tp += len(tp)
        total_fp += len(fp)
        total_fn += len(fn)

        for b in fn:
            if b in known_brands_norm:
                matching_misses[b] += 1
            else:
                oov_misses[b] += 1
        for b in fp:
            false_positives[b] += 1

        precision = len(tp) / (len(tp) + len(fp)) if (tp or fp) else None
        recall = len(tp) / (len(tp) + len(fn)) if (tp or fn) else None
        per_article.append({
            "id": aid,
            "title": article["title"][:60],
            "gold": sorted(gold),
            "predicted": sorted(predicted),
            "tp": sorted(tp),
            "fp": sorted(fp),
            "fn": sorted(fn),
            "precision": precision,
            "recall": recall,
        })

    precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) else 0.0
    recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    print("=== Brand Extraction Evaluation ===")
    print(f"Articles scored: {len(per_article)}")
    print(f"TP={total_tp}  FP={total_fp}  FN={total_fn}")
    print(f"Precision: {precision:.3f}")
    print(f"Recall:    {recall:.3f}")
    print(f"F1:        {f1:.3f}")

    if false_positives:
        print("\n-- False positives (predicted but not confirmed) --")
        for b, n in false_positives.most_common():
            print(f"  {b:<20} x{n}")

    if matching_misses:
        print("\n-- Missed despite being in KNOWN_BRANDS (matching bug?) --")
        for b, n in matching_misses.most_common():
            print(f"  {b:<20} x{n}")

    if oov_misses:
        print("\n-- Missed because not in KNOWN_BRANDS (coverage gap) --")
        for b, n in oov_misses.most_common():
            print(f"  {b:<20} x{n}")

    out_path = os.path.join(os.path.dirname(__file__), "eval_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "tp": total_tp,
            "fp": total_fp,
            "fn": total_fn,
            "false_positives": dict(false_positives),
            "matching_misses": dict(matching_misses),
            "oov_misses": dict(oov_misses),
            "per_article": per_article,
        }, f, indent=2, ensure_ascii=False)
    print(f"\nSaved full results to {out_path}")


if __name__ == "__main__":
    main()
