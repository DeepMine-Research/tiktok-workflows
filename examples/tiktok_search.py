"""Run a small TikTok keyword search and print JSON Lines (Python 3.9+)."""
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ENDPOINT = (
    "https://api.apify.com/v2/actors/deepmine~tiktok-search-api/run-sync-get-dataset-items"
    "?timeout=90&maxTotalChargeUsd=0.10&format=json&clean=true&limit=100"
)


def main():
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        sys.exit("Set APIFY_TOKEN before running this example.")
    body = Path(__file__).with_name("search-input.json").read_bytes()
    request = Request(ENDPOINT, body, {
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"
    })
    try:
        with urlopen(request, timeout=110) as response:
            rows = json.load(response)
    except HTTPError as exc:
        sys.exit(f"Apify returned HTTP {exc.code}. Check your Apify Runs page before retrying.")
    except (URLError, TimeoutError):
        sys.exit("Lost contact with Apify. Check your Apify Runs page before retrying.")
    if not isinstance(rows, list):
        sys.exit("Expected an Apify dataset array.")
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))
    if not rows:
        print("The Actor returned no rows.", file=sys.stderr)


if __name__ == "__main__":
    main()
