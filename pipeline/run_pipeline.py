# pipeline/run_pipeline.py
# Master pipeline runner — runs all stages in correct order

import sys
import os
import time

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))


def run():
    start = time.time()
    print("=" * 50)
    print("  FASHION BRAND INTELLIGENCE PIPELINE")
    print("=" * 50)

    # ── Stage 1: RSS Collection ────────────────────────────
    print("\n[1/6] Running RSS Collector...")
    from pipeline.collectors.rss_collector import run_rss_collector
    rss = run_rss_collector()

    # ── Stage 2: Web Scraper ───────────────────────────────
    print("\n[2/6] Running Web Scraper...")
    from pipeline.collectors.scraper import run_scraper
    run_scraper()

    # ── Stage 3: NLP Cleaner ───────────────────────────────
    print("\n[3/6] Running NLP Cleaner...")
    from pipeline.cleaner import run_cleaner
    run_cleaner()

    # ── Stage 4: Trend Engine ──────────────────────────────
    print("\n[4/6] Running Trend Engine...")
    from pipeline.trend_engine import run_trend_engine
    run_trend_engine()

    # ── Stage 5: Growth Engine ─────────────────────────────
    print("\n[5/6] Running Growth Engine...")
    from pipeline.growth_engine import run_growth_engine
    run_growth_engine()

    # ── Stage 6: Brand + Insight + Outfit engines ──────────
    print("\n[6/6] Running Intelligence Engines...")
    from pipeline.brand_engine import run_brand_engine
    from pipeline.insight_engine import run_insight_engine
    from pipeline.outfit_engine import run_outfit_engine

    run_brand_engine()
    run_insight_engine()
    run_outfit_engine()

    elapsed = round(time.time() - start, 1)
    print("\n" + "=" * 50)
    print(f"  PIPELINE COMPLETE in {elapsed}s")
    print("  All data saved to data/processed/")
    print("=" * 50)


if __name__ == "__main__":
    run()