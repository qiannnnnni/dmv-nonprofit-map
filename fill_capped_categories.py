"""
Fill in the two combinations that hit ProPublica's 10,000-result pagination
ceiling even after splitting by state + NTEE category: MD/Human Services and
VA/Human Services. Splits further by IRS subsection code (c_code).

Run this AFTER pull_propublica_dmv.py. It only re-fetches the two capped
combos, then you re-run combine_raw_data.py to rebuild the full CSV.

Usage: python fill_capped_categories.py
"""

import requests
import time
import json
import os

BASE_URL = "https://projects.propublica.org/nonprofits/api/v2/search.json"
RAW_DATA_DIR = "raw_data"

# The specific state + NTEE category combos that hit the 10,000 ceiling
CAPPED_COMBOS = [
    ("MD", 5),
    ("VA", 5),
]

# IRS subsection codes (501(c)(X) types). Most nonprofits are (3), but we loop
# a wide range since querying an invalid code just returns zero results.
C_CODES = list(range(2, 93))

os.makedirs(RAW_DATA_DIR, exist_ok=True)


def fetch_orgs(state_code, ntee_id, c_code):
    all_orgs = []
    page = 0

    while True:
        params = {
            "state[id]": state_code,
            "ntee[id]": ntee_id,
            "c_code[id]": c_code,
            "page": page,
        }
        response = requests.get(BASE_URL, params=params)

        if response.status_code == 404:
            # This subsection code likely isn't valid for this combo — skip it
            break

        if response.status_code == 400:
            print(f"{state_code}/ntee{ntee_id}/c{c_code}: STILL hit the limit "
                  f"at page {page} — needs even finer splitting.")
            break

        response.raise_for_status()
        data = response.json()

        organizations = data.get("organizations", [])
        if not organizations:
            break

        raw_path = os.path.join(
            RAW_DATA_DIR, f"{state_code}_ntee{ntee_id}_c{c_code}_page{page}.json"
        )
        with open(raw_path, "w") as f:
            json.dump(data, f)

        all_orgs.extend(organizations)
        page += 1
        time.sleep(0.5)

    return all_orgs


def main():
    for state, ntee_id in CAPPED_COMBOS:
        print(f"\nFilling in {state} / NTEE category {ntee_id} by subsection code...")
        combo_total = 0
        for c_code in C_CODES:
            orgs = fetch_orgs(state, ntee_id, c_code)
            if orgs:
                print(f"  {state}/ntee{ntee_id}/c{c_code}: {len(orgs)} orgs")
                combo_total += len(orgs)
        print(f"{state}/ntee{ntee_id} total collected via subsection split: {combo_total}")

    print("\nDone. Now run: python combine_raw_data.py to rebuild the full CSV.")


if __name__ == "__main__":
    main()