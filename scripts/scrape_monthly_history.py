#!/usr/bin/env python3
"""
Pulls 12-month monthly rating & review volume history (2025-12-01 onward)
for Paytm for Business, PhonePe Business, and BharatPe for Business.
Stores compact monthly aggregates in data/monthly_history.json.
"""
import json
import os
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import certifi
from google_play_scraper import Sort, reviews

os.environ["SSL_CERT_FILE"] = certifi.where()

APPS = [
    ("paytm", "com.paytm.business"),
    ("phonepe", "com.phonepe.app.business"),
    ("bharatpe", "com.bharatpe.app"),
]

CUTOFF_DATE = "2025-12-01"
OUT_PATH = Path(__file__).resolve().parent.parent / "data" / "monthly_history.json"


def pull_12m_stats(key: str, pkg: str):
    token = None
    seen = set()
    by_month = defaultdict(lambda: {"count": 0, "sumScore": 0, "lowCount": 0, "oneStar": 0})
    total = 0
    oldest_seen = None
    reached_cutoff = False

    for batch_idx in range(80):  # up to 40,000 reviews safety cap
        res, token = reviews(
            pkg,
            lang="en",
            country="in",
            sort=Sort.NEWEST,
            count=500,
            continuation_token=token,
        )
        if not res:
            break
        added = 0
        for r in res:
            rid = r.get("reviewId")
            if rid in seen:
                continue
            seen.add(rid)
            at = r.get("at")
            if not isinstance(at, datetime):
                continue
            d = at.strftime("%Y-%m-%d")
            if oldest_seen is None or d < oldest_seen:
                oldest_seen = d
            if d < CUTOFF_DATE:
                reached_cutoff = True
                continue
            m = d[:7]
            s = int(r.get("score") or 0)
            by_month[m]["count"] += 1
            by_month[m]["sumScore"] += s
            if s <= 2:
                by_month[m]["lowCount"] += 1
            if s == 1:
                by_month[m]["oneStar"] += 1
            total += 1
            added += 1

        if (batch_idx + 1) % 5 == 0 or reached_cutoff:
            print(f"  [{key}] batch {batch_idx+1}: total_in_window={total}, oldest={oldest_seen}", flush=True)
        if reached_cutoff or token is None:
            break
        time.sleep(0.15)

    months = []
    for m in sorted(by_month.keys()):
        b = by_month[m]
        c = b["count"]
        months.append(
            {
                "month": m,
                "count": c,
                "avgRating": round(b["sumScore"] / c, 2) if c else 0,
                "lowSharePct": round(b["lowCount"] / c * 100, 1) if c else 0,
                "oneStarSharePct": round(b["oneStar"] / c * 100, 1) if c else 0,
            }
        )
    return {
        "package": pkg,
        "cutoffDate": CUTOFF_DATE,
        "reachedCutoff": reached_cutoff,
        "oldestSeen": oldest_seen,
        "totalIn12mWindow": total,
        "months": months,
    }


def main():
    result = {"cutoffDate": CUTOFF_DATE, "apps": {}}
    for key, pkg in APPS:
        print(f"Pulling 12m history for {key} ({pkg})...", flush=True)
        result["apps"][key] = pull_12m_stats(key, pkg)
    OUT_PATH.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Saved 12-month history to {OUT_PATH}")


if __name__ == "__main__":
    main()
