"""
Combine the raw JSON page files already sitting in raw_data/ into one CSV,
without hitting the ProPublica API again.

Useful if a run got interrupted (e.g. hit the API's ~10,000 result pagination
limit for a state) but the individual pages were already saved successfully.

Usage: python combine_raw_data.py
"""

import json
import os
import pandas as pd

RAW_DATA_DIR = "raw_data"
OUTPUT_CSV = "dmv_nonprofits.csv"


def main():
    all_orgs = []

    for filename in sorted(os.listdir(RAW_DATA_DIR)):
        if not filename.endswith(".json"):
            continue

        filepath = os.path.join(RAW_DATA_DIR, filename)
        with open(filepath) as f:
            data = json.load(f)

        organizations = data.get("organizations", [])
        all_orgs.extend(organizations)

    df = pd.DataFrame(all_orgs)
    print(f"Combined {len(df)} organizations from {RAW_DATA_DIR}/")

    before = len(df)
    df = df.drop_duplicates(subset="ein")
    after = len(df)
    if before != after:
        print(f"Removed {before - after} duplicate EIN(s)")

    df.to_csv(OUTPUT_CSV, index=False)
    print(f"Saved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()