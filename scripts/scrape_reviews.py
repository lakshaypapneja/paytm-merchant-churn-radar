#!/usr/bin/env python3
"""
Scrape newest public Google Play reviews for:
  - Paytm for Business (com.paytm.business)
  - PhonePe Business (com.phonepe.app.business)
  - BharatPe for Business (com.bharatpe.app)

Saves raw metadata + reviews to data/raw_reviews.json.
"""
import json
import os
import ssl
import time
from datetime import datetime, timezone
from pathlib import Path

import certifi
from google_play_scraper import Sort, app as gp_app, reviews

os.environ["SSL_CERT_FILE"] = certifi.where()

APPS = [
    {
        "key": "paytm",
        "name": "Paytm for Business",
        "package": "com.paytm.business",
    },
    {
        "key": "phonepe",
        "name": "PhonePe Business",
        "package": "com.phonepe.app.business",
    },
    {
        "key": "bharatpe",
        "name": "BharatPe for Business",
        "package": "com.bharatpe.app",
    },
]

MAX_REVIEWS = 2000
BATCH_SIZE = 200
OUT_DIR = Path(__file__).resolve().parent.parent / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def fetch_app_reviews(pkg: str, target: int = MAX_REVIEWS):
    all_rows = []
    seen_ids = set()
    token = None
    attempts = 0

    while len(all_rows) < target and attempts < 40:
        attempts += 1
        batch_count = min(BATCH_SIZE, target - len(all_rows))
        result, token = reviews(
            pkg,
            lang="en",
            country="in",
            sort=Sort.NEWEST,
            count=batch_count,
            continuation_token=token,
        )
        if not result:
            break
        added = 0
        for r in result:
            rid = r.get("reviewId")
            if rid and rid in seen_ids:
                continue
            if rid:
                seen_ids.add(rid)
            at = r.get("at")
            replied_at = r.get("repliedAt")
            all_rows.append(
                {
                    "id": rid,
                    "user": r.get("userName") or "Anonymous",
                    "score": int(r.get("score") or 0),
                    "content": (r.get("content") or "").strip(),
                    "at": at.strftime("%Y-%m-%dT%H:%M:%S") if isinstance(at, datetime) else str(at or ""),
                    "date": at.strftime("%Y-%m-%d") if isinstance(at, datetime) else str(at or "")[:10],
                    "thumbsUp": int(r.get("thumbsUpCount") or 0),
                    "appVersion": r.get("reviewCreatedVersion") or "",
                    "reply": (r.get("replyContent") or "").strip(),
                    "repliedAt": replied_at.strftime("%Y-%m-%d") if isinstance(replied_at, datetime) else "",
                }
            )
            added += 1
        if token is None or added == 0:
            break
        time.sleep(0.25)

    return all_rows


def main():
    output = {
        "scrapedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "targetPerApp": MAX_REVIEWS,
        "apps": {},
    }

    for spec in APPS:
        pkg = spec["package"]
        print(f"Fetching store metadata for {spec['name']} ({pkg})...")
        meta = gp_app(pkg, lang="en", country="in")
        print(f"  Title: {meta.get('title')} | Score: {meta.get('score')} | Ratings: {meta.get('ratings')} | Installs: {meta.get('installs')}")
        print(f"Fetching up to {MAX_REVIEWS} newest reviews...")
        rows = fetch_app_reviews(pkg, MAX_REVIEWS)
        dates = sorted([r["date"] for r in rows if r["date"]])
        min_d = dates[0] if dates else ""
        max_d = dates[-1] if dates else ""
        print(f"  Retrieved {len(rows)} reviews | Date range: {min_d} to {max_d}")

        output["apps"][spec["key"]] = {
            "key": spec["key"],
            "name": spec["name"],
            "storeTitle": meta.get("title"),
            "developer": meta.get("developer"),
            "package": pkg,
            "storeUrl": f"https://play.google.com/store/apps/details?id={pkg}&hl=en_IN&gl=IN",
            "storeScore": round(float(meta.get("score") or 0), 2),
            "storeRatings": int(meta.get("ratings") or 0),
            "storeReviews": int(meta.get("reviews") or 0),
            "installs": meta.get("installs") or "",
            "retrievedCount": len(rows),
            "rawMinDate": min_d,
            "rawMaxDate": max_d,
            "reviews": rows,
        }

    out_path = OUT_DIR / "raw_reviews.json"
    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved raw reviews to {out_path}")


if __name__ == "__main__":
    main()
