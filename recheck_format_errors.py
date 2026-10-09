"""
Targeted re-geocoding pass: only retries the organizations whose CLEANED
address actually changed under the improved cleaning logic (per Deepali's
guidance — improve cleaning and try a second pass on the recoverable
subset, don't chase the rest).

Also assigns the audit-friendly `geocode_reason` field to every row:
geocoded, po_box, pmb, care_of, format_error, geocoder_no_match,
source_data_error.

Usage: python recheck_format_errors.py
"""

import pandas as pd
import time
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

from geocode_pilot import clean_address, classify_geocode_reason

INPUT_CSV = "dc_nonprofits_geocoded_full.csv"
OUTPUT_CSV = "dc_nonprofits_geocoded_final.csv"

geolocator = Nominatim(user_agent="dmv_nonprofit_map_dcds_project")
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)


def main():
    df = pd.read_csv(INPUT_CSV, low_memory=False)

    already_mapped = df["geocode_status"].isin(["success", "success_raw_fallback"])

    # Re-clean every unmapped address with the improved logic.
    df["cleaned_address_v2"] = df["address"].apply(clean_address)

    # THE FIX: retry anything unmapped whose cleaned address actually
    # changed under the new logic — regardless of what category it would
    # fall into. Category assignment happens AFTER we know whether the
    # retry worked, not before.
    address_changed = df["cleaned_address_v2"] != df["cleaned_address"].fillna("")
    needs_retry = df[~already_mapped & address_changed].copy()

    print(f"Total rows: {len(df)}")
    print(f"Worth retrying with improved cleaning: {len(needs_retry)}")

    recovered = 0
    for i, row in enumerate(needs_retry.itertuples(), start=1):
        if i % 25 == 0 or i == 1:
            print(f"  [{i}/{len(needs_retry)}]...")

        full_address = f"{row.cleaned_address_v2}, Washington, DC {row.zipcode}"
        try:
            location = geocode(full_address)
        except Exception:
            location = None
        time.sleep(1)

        if location:
            recovered += 1
            df.loc[df["ein"] == row.ein, ["lat", "lon", "geocode_status"]] = [
                location.latitude, location.longitude, "success"
            ]

    print(f"\nRecovered {recovered} additional organizations out of {len(needs_retry)} retried")

    # NOW assign the final reason code, using each row's final status and
    # best-available cleaned address.
    df["final_cleaned_address"] = df["cleaned_address_v2"].where(
        df["cleaned_address_v2"].notna(), df["cleaned_address"]
    )
    df["geocode_reason"] = df.apply(
        lambda r: classify_geocode_reason(r["geocode_status"], r["address"], r["final_cleaned_address"]),
        axis=1,
    )

    print("\n=== Final geocode_reason breakdown ===")
    print(df["geocode_reason"].value_counts())

    df.drop(columns=["cleaned_address_v2", "final_cleaned_address"]).to_csv(OUTPUT_CSV, index=False)
    print(f"\nSaved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()