"""
Pull all DC, MD, and VA nonprofit records from ProPublica's Nonprofit Explorer API
and save them to a CSV file.

Usage: python pull_propublica_dmv.py
"""

import requests
import pandas as pd
import time
import json
import os

BASE_URL = "https://projects.propublica.org/nonprofits/api/v2/search.json"
STATES = ["DC", "MD", "VA"]
# ProPublica's NTEE major category IDs — querying by state alone can exceed
# the API's ~10,000 result ceiling, so we split by category too.
NTEE_CATEGORIES = list(range(1, 11))  # 1 through 10
RAW_DATA_DIR = "raw_data"
OUTPUT_CSV = "dmv_nonprofits.csv"

os.makedirs(RAW_DATA_DIR, exist_ok=True)


def fetch_orgs(state_code, ntee_id):
    """Pull every organization for a given state + NTEE category, paginating."""
    all_orgs = []
    page = 0

    while True:
        params = {"state[id]": state_code, "ntee[id]": ntee_id, "page": page}
        response = requests.get(BASE_URL, params=params)

        if response.status_code == 400:
            # Even a single state+category slice can still hit the limit for
            # very large categories (e.g. Human Services in a big state).
            # Flag it clearly so we know to split further later if needed.
            print(f"{state_code}/ntee{ntee_id}: STILL hit the pagination limit "
                  f"at page {page} ({len(all_orgs)} orgs). This slice needs "
                  f"further splitting.")
            break

        response.raise_for_status()
        data = response.json()

        raw_path = os.path.join(RAW_DATA_DIR, f"{state_code}_ntee{ntee_id}_page{page}.json")
        with open(raw_path, "w") as f:
            json.dump(data, f)

        organizations = data.get("organizations", [])
        if not organizations:
            break

        all_orgs.extend(organizations)
        print(f"{state_code}/ntee{ntee_id}: pulled page {page}, {len(organizations)} orgs "
              f"(running total: {len(all_orgs)})")

        page += 1
        time.sleep(0.5)

    return all_orgs


def main():
    all_results = []

    for state in STATES:
        for ntee_id in NTEE_CATEGORIES:
            print(f"\nFetching {state} / NTEE category {ntee_id}...")
            results = fetch_orgs(state, ntee_id)
            all_results.extend(results)

    df = pd.DataFrame(all_results)
    print(f"\nTotal organizations pulled: {len(df)}")

    # A quick dedupe just in case the same EIN somehow shows up twice
    before = len(df)
    df = df.drop_duplicates(subset="ein")
    after = len(df)
    if before != after:
        print(f"Removed {before - after} duplicate EIN(s)")

    df.to_csv(OUTPUT_CSV, index=False)
    print(f"Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()