"""AIEN4101 – Turkish App Reviews – data collection (Milestone 2).

One script does everything:
  1. checks that all 12 apps exist on Google Play
  2. pilot run: 100 reviews of the first app  -> pilot/
  3. full run: up to 2,000 newest reviews per app -> data/raw/

Run it (in the folder where this file is):
    python3 -m pip install google-play-scraper pandas
    python3 collect_all.py

Privacy (proposal Section 6): userName and userImage are dropped here
and never written to disk.
"""
import json
import random
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import pandas as pd
from google_play_scraper import Sort, app, reviews

# display name -> (category, Google Play package id)
APPS = {
    "İşCep":                        ("Banking",                   "com.pozitron.iscep"),
    "Garanti BBVA Mobile":          ("Banking",                   "com.garanti.cepsubesi"),
    "Trendyol":                     ("E-commerce",                "trendyol.com"),
    "Hepsiburada":                  ("E-commerce",                "com.pozitron.hepsiburada"),
    "Yemeksepeti":                  ("Food and grocery delivery", "com.inovel.app.yemeksepeti"),
    "Getir":                        ("Food and grocery delivery", "com.getir"),
    "BiTaksi":                      ("Transport",                 "com.bitaksi.musteri"),
    "İstanbulkart":                 ("Transport",                 "com.belbim.istanbulkart"),
    "e-Devlet Kapısı":              ("Government",                "tr.gov.turkiye.edevlet.kapisi"),
    "MHRS":                         ("Government",                "tr.gov.saglik.MHRSMOBIL"),
    "Turkcell Dijital Operatör":    ("Telecom",                   "com.ttech.android.onlineislem"),
    "Türk Telekom Online İşlemler": ("Telecom",                   "com.tmob.AveaOIM"),
}

LANG, COUNTRY = "tr", "tr"
BATCH = 200                        # reviews per request
MAX_PER_APP = 2000
DROP = ["userName", "userImage"]   # personal data, never stored
COLS = ["app_name", "category", "app_id", "reviewId", "score", "content", "at",
        "thumbsUpCount", "reviewCreatedVersion", "appVersion",
        "replyContent", "repliedAt"]


def now():
    return datetime.now(timezone.utc).astimezone()


def check_apps():
    print("STEP 1: checking apps on Google Play")
    info = {}
    for name, (cat, app_id) in APPS.items():
        try:
            d = app(app_id, lang=LANG, country=COUNTRY)
            info[name] = {"store_title": d.get("title"), "store_score": d.get("score"),
                          "store_ratings": d.get("ratings"), "installs": d.get("installs")}
            print(f"  OK   {name:30s} -> {d.get('title')}")
        except Exception as e:
            info[name] = {"error": f"{type(e).__name__}: {e}"}
            print(f"  ERR  {name:30s} -> {app_id}: {e}")
        time.sleep(1)
    return info


def collect_app(app_id, max_reviews):
    rows, token, n_req = [], None, 0
    while len(rows) < max_reviews:
        n = min(BATCH, max_reviews - len(rows))
        if token is None:
            batch, token = reviews(app_id, lang=LANG, country=COUNTRY,
                                   sort=Sort.NEWEST, count=n)
        else:
            batch, token = reviews(app_id, continuation_token=token)
        n_req += 1
        if not batch:
            break
        for r in batch:
            for k in DROP:
                r.pop(k, None)
        rows.extend(batch)
        if token is None:
            break
        time.sleep(random.uniform(1.0, 2.0))   # polite pause between requests
    return rows[:max_reviews], n_req


def run(apps, max_reviews, out_dir, prefix, store_info=None):
    start = now()
    stamp = start.strftime("%Y%m%d")
    out_dir.mkdir(parents=True, exist_ok=True)
    all_rows, log_apps = [], []
    for name, (cat, app_id) in apps.items():
        t0 = time.time()
        print(f"  collecting {name} ...", flush=True)
        try:
            rows, n_req = collect_app(app_id, max_reviews)
            err = None
        except Exception as e:
            rows, n_req, err = [], 0, f"{type(e).__name__}: {e}"
        for r in rows:
            r.update(app_name=name, category=cat, app_id=app_id)
        all_rows.extend(rows)
        entry = {"app_name": name, "category": cat, "app_id": app_id,
                 "reviews": len(rows), "requests": n_req,
                 "seconds": round(time.time() - t0, 1), "error": err}
        if store_info:
            entry.update(store_info.get(name, {}))
        log_apps.append(entry)
        print(f"     -> {len(rows)} reviews" + (f"  ERROR: {err}" if err else ""), flush=True)
        time.sleep(random.uniform(3.0, 5.0))    # pause between apps

    df = pd.DataFrame(all_rows)
    df = df[[c for c in COLS if c in df.columns] + [c for c in df.columns if c not in COLS]]
    csv_path = out_dir / f"{prefix}_{stamp}.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8")
    log = {"run_start": start.isoformat(timespec="seconds"),
           "run_end": now().isoformat(timespec="seconds"),
           "package": "google-play-scraper " + version("google-play-scraper"),
           "lang": LANG, "country": COUNTRY, "sort": "NEWEST",
           "max_reviews_per_app": max_reviews, "dropped_fields": DROP,
           "output_file": str(csv_path), "total_rows": len(df), "apps": log_apps}
    log_path = out_dir / f"{prefix}_log_{stamp}.json"
    log_path.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  saved {len(df)} rows -> {csv_path}")
    return df


if __name__ == "__main__":
    store_info = check_apps()

    print("\nSTEP 2: pilot run (100 reviews of one app)")
    first = dict(list(APPS.items())[:1])
    pilot = run(first, 100, Path("pilot"), "pilot_reviews")
    print("  pilot columns:", list(pilot.columns))
    print("  pilot example:", str(pilot["content"].iloc[0])[:80] if len(pilot) else "-")

    print("\nSTEP 3: full run (this takes about 15-25 minutes)")
    run(APPS, MAX_PER_APP, Path("data/raw"), "reviews_raw", store_info)

    print("\nDONE. Send these two files back:")
    print("  data/raw/reviews_raw_<date>.csv")
    print("  data/raw/reviews_raw_log_<date>.json")
