"""
Full-scale geocoding for ALL DC nonprofits (~12,700 orgs), not just the
200-org pilot sample. Reuses the same address-cleaning and PO Box handling
logic already proven in geocode_pilot.py.

This will take several hours (roughly 12,700 orgs x ~1.5 seconds each,
since it makes two rate-limited API calls per org: ProPublica for the
address, then Nominatim to geocode it). It's designed to be safe to stop
and restart at any time — progress is saved after every single
organization, and re-running this script automatically skips anything
already processed.

Tip: to stop your Mac from going to sleep mid-run, launch it with:
    caffeinate python geocode_full_dc.py

Requires: same packages as geocode_pilot.py (this script imports from it
directly, so keep both files in the same folder)

Usage: python geocode_full_dc.py
"""

import requests
import pandas as pd
import time
import os
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

from geocode_pilot import clean_address, is_po_box, ORG_DETAIL_URL

INPUT_CSV = "dc_nonprofits_enriched.csv"   # the FULL DC dataset, not a sample
OUTPUT_CSV = "dc_nonprofits_geocoded_full.csv"

geolocator = Nominatim(user_agent="dmv_nonprofit_map_dcds_project")
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)


def fetch_address(ein):
    url = ORG_DETAIL_URL.format(ein=ein)
    response = requests.get(url)
    if response.status_code != 200:
        return None
    data = response.json()
    org = data.get("organization", {})
    return {
        "address": org.get("address"),
        "city": org.get("city"),
        "state": org.get("state"),
        "zipcode": org.get("zipcode"),
    }


def load_already_processed():
    """Returns the set of EINs already saved, so a re-run can skip them."""
    if not os.path.exists(OUTPUT_CSV):
        return set()
    existing = pd.read_csv(OUTPUT_CSV)
    return set(existing["ein"].tolist())


def append_result(result):
    """Append one row to the output CSV immediately (progress is never lost)."""
    row_df = pd.DataFrame([result])
    write_header = not os.path.exists(OUTPUT_CSV)
    row_df.to_csv(OUTPUT_CSV, mode="a", header=write_header, index=False)


def main():
    df = pd.read_csv(INPUT_CSV, low_memory=False)
    already_done = load_already_processed()

    remaining = df[~df["ein"].isin(already_done)].copy()
    print(f"Total DC organizations: {len(df)}")
    print(f"Already processed (resuming from a prior run): {len(already_done)}")
    print(f"Remaining to process this run: {len(remaining)}\n")

    success_count = fail_count = po_box_count = no_address_count = 0

    for i, row in enumerate(remaining.itertuples(), start=1):
        ein = row.ein
        focus_area = getattr(row, "focus_area", None)

        if i % 100 == 0 or i == 1:
            print(f"[{i}/{len(remaining)}] EIN {ein}...")

        addr_data = fetch_address(ein)
        time.sleep(0.5)
        raw_address = addr_data.get("address") if addr_data else None

        if addr_data is None or not raw_address:
            no_address_count += 1
            append_result({
                "ein": ein, "name": row.name, "focus_area": focus_area,
                "address": None, "cleaned_address": None, "zipcode": None,
                "lat": None, "lon": None, "geocode_status": "no_address_returned"
            })
            continue

        if is_po_box(raw_address):
            po_box_count += 1
            append_result({
                "ein": ein, "name": row.name, "focus_area": focus_area,
                "address": raw_address, "cleaned_address": None,
                "zipcode": addr_data["zipcode"], "lat": None, "lon": None,
                "geocode_status": "po_box_no_geocode"
            })
            continue

        cleaned = clean_address(raw_address)
        full_address = f"{cleaned}, {addr_data['city']}, {addr_data['state']} {addr_data['zipcode']}"

        try:
            location = geocode(full_address)
        except Exception as e:
            location = None
            print(f"  Geocoding error: {e}")

        used_fallback = False
        if location is None:
            raw_full = f"{raw_address}, {addr_data['city']}, {addr_data['state']} {addr_data['zipcode']}"
            try:
                location = geocode(raw_full)
                used_fallback = True
            except Exception:
                location = None

        if location:
            success_count += 1
            append_result({
                "ein": ein, "name": row.name, "focus_area": focus_area,
                "address": raw_address, "cleaned_address": cleaned,
                "zipcode": addr_data["zipcode"],
                "lat": location.latitude, "lon": location.longitude,
                "geocode_status": "success_raw_fallback" if used_fallback else "success"
            })
        else:
            fail_count += 1
            append_result({
                "ein": ein, "name": row.name, "focus_area": focus_area,
                "address": raw_address, "cleaned_address": cleaned,
                "zipcode": addr_data["zipcode"], "lat": None, "lon": None,
                "geocode_status": "geocode_failed"
            })

    print("\n=== This run's results (see CSV for full running totals) ===")
    print(f"Success: {success_count} | Failed: {fail_count} | "
          f"PO Box: {po_box_count} | No address: {no_address_count}")
    print(f"Saved incrementally to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()