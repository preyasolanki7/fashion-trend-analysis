# pipeline/scheduler.py
# Runs the full pipeline on a schedule in a background thread.

import time
import threading
import logging
import os
import sys
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from config import PIPELINE_INTERVAL_HOURS, PIPELINE_RUN_ON_START

log = logging.getLogger("scheduler")
log.setLevel(logging.INFO)
if not log.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(
        "%(asctime)s  [SCHEDULER]  %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    ))
    log.addHandler(handler)
log.propagate = False


def run_full_pipeline():
    """Runs every pipeline stage in order."""
    log.info("Pipeline started")
    start = time.time()

    try:
        log.info("Stage 1/6  RSS collector...")
        from pipeline.collectors.rss_collector import run_rss_collector
        run_rss_collector()

        log.info("Stage 2/6  Web scraper...")
        from pipeline.collectors.scraper import run_scraper
        run_scraper()

        log.info("Stage 3/6  NLP cleaner...")
        from pipeline.cleaner import run_cleaner
        run_cleaner()

        log.info("Stage 4/6  Trend engine...")
        from pipeline.trend_engine import run_trend_engine
        run_trend_engine()

        log.info("Stage 5/6  Growth engine...")
        from pipeline.growth_engine import run_growth_engine
        run_growth_engine()

        log.info("Stage 6/6  Brand + Insight + Outfit engines...")
        from pipeline.brand_engine import run_brand_engine
        from pipeline.insight_engine import run_insight_engine
        from pipeline.outfit_engine import run_outfit_engine
        run_brand_engine()
        run_insight_engine()
        run_outfit_engine()

        elapsed = round(time.time() - start, 1)
        log.info(f"Pipeline complete in {elapsed}s")
        return True

    except Exception as e:
        log.error(f"Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def schedule_loop():
    """
    Background loop — runs pipeline immediately on start (optional),
    then repeats every PIPELINE_INTERVAL_HOURS.
    """
    interval_seconds = PIPELINE_INTERVAL_HOURS * 3600

    if PIPELINE_RUN_ON_START:
        log.info("Running pipeline on startup...")
        run_full_pipeline()
    else:
        log.info(f"Startup run skipped. First run in {PIPELINE_INTERVAL_HOURS} hours.")

    while True:
        log.info(f"Next run in {PIPELINE_INTERVAL_HOURS} hours...")
        time.sleep(interval_seconds)
        log.info("Scheduled pipeline run starting...")
        run_full_pipeline()


def start_scheduler():
    """
    Launches the scheduler in a daemon background thread.
    Daemon = thread dies when main process exits.
    """
    thread = threading.Thread(
        target=schedule_loop,
        name="PipelineScheduler",
        daemon=True,
    )
    thread.start()
    log.info(
        f"Scheduler started — pipeline runs every "
        f"{PIPELINE_INTERVAL_HOURS} hours in background"
    )
    return thread