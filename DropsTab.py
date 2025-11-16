#!/usr/bin/env python3
# Script to fetch data via API from DropsTab.com
# Pro API key required: here read in from DropsTab_API_key.txt (first line)
# Requests data from DropsTab endpoints "fundingRounds", "investors", and "investors/{investorSlug}"
# Writes ONE JSON per endpoint to data/raw/

import json, time
from pathlib import Path
from datetime import datetime, UTC
import requests

# Basic setups
API_BASE = "https://public-api.dropstab.com/api/v1"
DT_API = Path("DropsTab_API_key.txt").read_text().splitlines()[0].strip()
HEADERS = {"x-dropstab-api-key": DT_API, "accept": "*/*"}
PAGE_SIZE = 100    # Used for both list endpoints
SLEEP_SEC = 0.75   # Pause between calls: limit depends on selected DropsTab plan

# Set up paths and filenames
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
RAW_DIR = DATA_DIR/"raw"
RAW_DIR.mkdir(exist_ok=True)
TIMESTAMP = datetime.now(UTC).strftime("%Y%m%d")
FUND_ROUNDS_FILE = RAW_DIR/f"fundingRounds_all_{TIMESTAMP}.json"
INVS_LIST_FILE = RAW_DIR/f"investors_list_all_{TIMESTAMP}.json"
INVS_DET_FILE = RAW_DIR/f"investors_details_all_{TIMESTAMP}.json"
RESULTS_FILE = RAW_DIR/"results_overview.json"

# 0) Defining a helper function for case handling of requests
def GET(path, params=None, timeout=10):
    """Minimal GET with one retry if error 429 occurs."""
    url = path if path.startswith("http") else f"{API_BASE}/{path.lstrip('/')}"
    resp = requests.get(url, headers=HEADERS, params=params or {}, timeout=timeout)
    if resp.status_code == 429:
        time.sleep(int(resp.headers.get("Retry-After", "2")))
        resp = requests.get(url, headers=HEADERS, params=params or {}, timeout=timeout)
    try:
        payload = resp.json()
    except ValueError:
        payload = resp.text
    if not resp.ok:
        raise RuntimeError(f"GET {resp.status_code} :: {url}\nParams={params}\nResp={payload}")
    return payload

# 1) fundingRounds -> accumulate all pages into one list
all_rounds = []
page = 0  # Docs states that currentPage is 0-indexed
while True:
    params = {"page": page, "pageSize": PAGE_SIZE}
    resp = GET("fundingRounds", params=params)
    fund_round_dict = resp.get("data", {}) if isinstance(resp, dict) else {}
    content = fund_round_dict.get("content", [])
    all_rounds.extend(content)
    total_pages = fund_round_dict.get("totalPages")
    current_page = fund_round_dict.get("currentPage")
    print(f"[fundingRounds] page {current_page}/{total_pages-1} with {len(content)} items")
    # Stop if last page or no pagination info
    if current_page >= total_pages - 1 or len(content) == 0:
        break
    page += 1
    time.sleep(SLEEP_SEC)

FUND_ROUNDS_FILE.write_text(json.dumps({
    "data_ts_utc": datetime.now(UTC).isoformat(timespec="seconds"),
    "status": "ok",
    "endpoint": "fundingRounds",
    "items": all_rounds
}, indent=2))
print(f"Finished writing {FUND_ROUNDS_FILE} (items: {len(all_rounds)})")

# 2) investors -> accumulate all pages into one list
all_invs_list = []
page = 0
while True:
    params = {"page": page, "pageSize": PAGE_SIZE}
    resp = GET("investors", params=params)
    invs_dict = resp.get("data", {}) if isinstance(resp, dict) else {}
    content = invs_dict.get("content", [])
    all_invs_list.extend(content)
    total_pages = invs_dict.get("totalPages")
    current_page = invs_dict.get("currentPage")
    print(f"[investors] page {current_page}/{total_pages-1} with {len(content)} items")
    if current_page >= total_pages - 1 or len(content) == 0:
        break
    page += 1
    time.sleep(SLEEP_SEC)

INVS_LIST_FILE.write_text(json.dumps({
    "data_ts_utc": datetime.now(UTC).isoformat(timespec="seconds"),
    "status": "ok",
    "endpoint": "investors",
    "items": all_invs_list
}, indent=2))
print(f"Finished writing {INVS_LIST_FILE} (items: {len(all_invs_list)})")

# 3) investors/{investorSlug} detail -> for each seen slug, fetch once and save details in one file
seen_slugs = set()
# From fundingsRounds
for round in all_rounds:
    invs = round.get("investors") or []
    if isinstance(invs, list):
        for inv in invs:
            slug = inv.get("investorSlug") or inv.get("slug") or inv.get("id")
            if slug: seen_slugs.add(str(slug))
# From investors list
for inv in all_invs_list:
    slug = inv.get("investorSlug") or inv.get("slug") or inv.get("id")
    if slug: seen_slugs.add(str(slug))

all_inv_details = []
for i, slug in enumerate(sorted(seen_slugs), 1):
    resp = GET(f"investors/{slug}")
    inv_dict = resp.get("data", resp) if isinstance(resp, dict) else resp
    all_inv_details.append(inv_dict)
    if i % 50 == 0:
        print(f"[investors_details] fetched {i}/{len(seen_slugs)}")
    time.sleep(SLEEP_SEC)

INVS_DET_FILE.write_text(json.dumps({
    "data_ts_utc": datetime.now(UTC).isoformat(timespec="seconds"),
    "status": "ok",
    "endpoint": "investors/{slug}",
    "items": all_inv_details
}, indent=2))
print(f"Finished writing {INVS_DET_FILE} (items: {len(all_inv_details)})")

# 4) Final results overview
results = {
    "generated_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
    "api_base": API_BASE,
    "endpoints": {
        "funding_rounds": "fundingRounds",
        "investors_list": "investors",
        "investors_details": "investors/{investorSlug}",
    },
    "files": {
        "funding_rounds": FUND_ROUNDS_FILE.name,
        "investors_list": INVS_LIST_FILE.name,
        "investors_details": INVS_DET_FILE.name,
    },
    "counts": {
        "funding_round_items": len(all_rounds),
        "investors_list_items": len(all_invs_list),
        "investors_details_items": len(all_inv_details),
    }
}
RESULTS_FILE.write_text(json.dumps(results, indent=2))
print(f"Finished writing {RESULTS_FILE}")
