"""
Geospatial pilot: pull address data for a small sample of DC organizations
from ProPublica's per-org detail endpoint, then attempt to geocode each
address. Reports success rate and common failure patterns BEFORE committing
to any approach for the full dataset, per Deepali's guidance.

Requires: pip install geopy

Usage: python geocode_pilot.py
"""

import re
import requests
import pandas as pd
import time
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

INPUT_CSV = "dc_nonprofits_enriched.csv"
OUTPUT_CSV = "dc_geocode_pilot_results.csv"
SAMPLE_SIZE = 200  # per Deepali's suggested 100-500 range

ORG_DETAIL_URL = "https://projects.propublica.org/nonprofits/api/v2/organizations/{ein}.json"

# Nominatim requires a descriptive user_agent identifying your app
geolocator = Nominatim(user_agent="dmv_nonprofit_map_dcds_project")
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1)  # respect usage policy

# Matches suite/unit/floor/apartment markers, optionally followed by an
# alphanumeric identifier, e.g. "STE 1000", "APT 109", "3RD FL", "#204"
# Note: "#" must be escaped as "\#" below — in VERBOSE mode, an unescaped "#"
# is read as the start of a comment, not a literal character.
SUITE_UNIT_PATTERN = re.compile(
    r"""
    \b(ste|suite|unit|apt|apartment|fl|floor|rm|room|no|number|bldg|building|
       lbby|lobby|bsmt|basement|ph|penthouse|\#)\b
    \.?\s*[-\#]?\s*[a-z0-9]*     # optional identifier like "1000" or "300w"
    |
    \b(first|second|third|fourth|fifth|sixth)\s+(fl|floor)\b   # spelled-out ordinals
    |
    \b(fl|ste|apt|unit|rm)\d+\b   # fused suffix+number with no space, e.g. "FL3"
    |
    \b\d{1,4}[a-z]{0,2}\s*$      # a bare trailing number, incl. ordinals like
                                 # "3RD" or "1ST" (e.g. "... AVE SE 101")
    |
    \b[a-z]\d{2,5}\s*$           # a bare trailing letter+digits suite code,
                                 # e.g. "S904", "N204"
    """,
    re.IGNORECASE | re.VERBOSE,
)

# House number fused directly into the street name with no space, e.g.
# "1401MASSACHUSETTS AVE NW" — inserts a space so the geocoder can parse it
# as two separate tokens instead of one unrecognized blob.
NO_SPACE_CONCAT_PATTERN = re.compile(r'^(\d+)([A-Za-z]{4,})')

PO_BOX_PATTERN = re.compile(r"p\.?\s*o\.?\s*box|post office box", re.IGNORECASE)
PMB_PATTERN = re.compile(r"\bPMB\b", re.IGNORECASE)
CARE_OF_PATTERN = re.compile(r"^\s*(C/?O\b|CO\s[A-Z])", re.IGNORECASE)


def is_po_box(address):
    """True if the address is a PO Box, which can't be geocoded to a real point."""
    if not address:
        return False
    return bool(PO_BOX_PATTERN.search(address))


def is_pmb(address):
    """True if the address is a PMB (private mailbox), same limitation as a PO Box."""
    if not address:
        return False
    return bool(PMB_PATTERN.search(address))


def is_care_of(address):
    """True if the address is a 'care of' (C/O) address pointing to a third party."""
    if not address:
        return False
    return bool(CARE_OF_PATTERN.match(address.strip()))


def fix_concatenated_address(address):
    """Insert a space where a house number runs directly into a street name."""
    if not address:
        return address
    return NO_SPACE_CONCAT_PATTERN.sub(r'\1 \2', address)


def clean_address(address):
    """
    Strip suite/unit/floor/apartment suffixes that trip up the free geocoder,
    and fix house-number-fused-into-street-name issues (e.g.
    "1401MASSACHUSETTS AVE NW" -> "1401 MASSACHUSETTS AVE NW"). We only need
    building-level precision for a map, not which floor an org is on, so
    this information is safe to drop for geocoding purposes only (the
    original address is still kept in the output for reference).

    Applied repeatedly since some addresses have multi-part trailing
    suffixes (e.g. "3RD FL", "190-342") that only fully clear after a
    couple of passes.
    """
    if not address:
        return address
    cleaned = fix_concatenated_address(address)
    for _ in range(3):
        new_cleaned = SUITE_UNIT_PATTERN.sub("", cleaned)
        new_cleaned = re.sub(r"\s{2,}", " ", new_cleaned).strip(" ,-")
        if new_cleaned == cleaned:
            break
        cleaned = new_cleaned
    return cleaned


def classify_geocode_reason(geocode_status, address, cleaned_address):
    """
    Assigns one of Deepali's requested audit categories:
    geocoded, po_box, pmb, care_of, format_error, geocoder_no_match,
    source_data_error.

    This runs AFTER clean_address() and the geocoding attempt, so
    'format_error' here means an issue our cleaning didn't fully resolve,
    not one it already fixed (those become 'geocoded').
    """
    if geocode_status in ("success", "success_raw_fallback"):
        return "geocoded"
    if geocode_status == "po_box_no_geocode":
        return "po_box"

    address = address or ""
    if is_pmb(address):
        return "pmb"
    if is_care_of(address):
        return "care_of"

    # If the address still shows a fixable pattern even after cleaning,
    # it's a format issue worth further attention, not a true dead end.
    still_has_format_issue = (
        bool(NO_SPACE_CONCAT_PATTERN.search(cleaned_address or address))
        or bool(re.search(r"\b(fl|ste|apt|unit|rm)\d", cleaned_address or address, re.IGNORECASE))
    )
    if still_has_format_issue:
        return "format_error"

    # If cleaning didn't change anything, the address already looked fine —
    # the geocoder itself just didn't have a match for it.
    if (cleaned_address or address).strip() == address.strip():
        return "geocoder_no_match"

    # Cleaning changed something but it still failed, and it's not one of
    # the patterns above — likely a source data typo or irregular format.
    return "source_data_error"


def fetch_address(ein):
    """Pull address/city/state/zip for one org from the detail endpoint."""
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


def main():
    df = pd.read_csv(INPUT_CSV, low_memory=False)
    sample = df.sample(n=SAMPLE_SIZE, random_state=42).copy()

    results = []
    no_address_count = 0
    po_box_count = 0
    geocode_success_count = 0
    geocode_fail_count = 0

    for i, row in enumerate(sample.itertuples(), start=1):
        ein = row.ein
        focus_area = getattr(row, "focus_area", None)  # present if using the enriched file
        print(f"[{i}/{SAMPLE_SIZE}] EIN {ein}...")

        addr_data = fetch_address(ein)
        time.sleep(0.5)  # be polite to ProPublica's API too

        raw_address = addr_data.get("address") if addr_data else None

        if addr_data is None or not raw_address:
            no_address_count += 1
            results.append({
                "ein": ein, "name": row.name, "focus_area": focus_area,
                "address": None, "cleaned_address": None,
                "zipcode": None, "lat": None, "lon": None,
                "geocode_status": "no_address_returned"
            })
            continue

        # PO Boxes can't be geocoded to a real street location — flag them
        # separately rather than attempting (and failing) to geocode them.
        if is_po_box(raw_address):
            po_box_count += 1
            results.append({
                "ein": ein, "name": row.name, "focus_area": focus_area,
                "address": raw_address, "cleaned_address": None,
                "zipcode": addr_data["zipcode"], "lat": None, "lon": None,
                "geocode_status": "po_box_no_geocode"
            })
            continue

        cleaned = clean_address(raw_address)
        full_address_cleaned = f"{cleaned}, {addr_data['city']}, {addr_data['state']} {addr_data['zipcode']}"

        try:
            location = geocode(full_address_cleaned)
        except Exception as e:
            location = None
            print(f"  Geocoding error (cleaned): {e}")

        # If the cleaned version fails, fall back to trying the raw address
        # as-is, just in case the cleaning was too aggressive for this case.
        used_fallback = False
        if location is None:
            full_address_raw = f"{raw_address}, {addr_data['city']}, {addr_data['state']} {addr_data['zipcode']}"
            try:
                location = geocode(full_address_raw)
                used_fallback = True
            except Exception as e:
                location = None
                print(f"  Geocoding error (raw fallback): {e}")

        if location:
            geocode_success_count += 1
            results.append({
                "ein": ein, "name": row.name, "focus_area": focus_area,
                "address": raw_address, "cleaned_address": cleaned,
                "zipcode": addr_data["zipcode"],
                "lat": location.latitude, "lon": location.longitude,
                "geocode_status": "success_raw_fallback" if used_fallback else "success"
            })
        else:
            geocode_fail_count += 1
            results.append({
                "ein": ein, "name": row.name, "focus_area": focus_area,
                "address": raw_address, "cleaned_address": cleaned,
                "zipcode": addr_data["zipcode"], "lat": None, "lon": None,
                "geocode_status": "geocode_failed"
            })

    results_df = pd.DataFrame(results)
    results_df.to_csv(OUTPUT_CSV, index=False)

    print("\n=== Pilot results ===")
    print(f"Sample size: {SAMPLE_SIZE}")
    print(f"No address returned by API: {no_address_count} ({no_address_count/SAMPLE_SIZE*100:.1f}%)")
    print(f"PO Box (not geocodable to a point): {po_box_count} ({po_box_count/SAMPLE_SIZE*100:.1f}%)")
    print(f"Successfully geocoded: {geocode_success_count} ({geocode_success_count/SAMPLE_SIZE*100:.1f}%)")
    print(f"Geocoding failed even after cleaning: {geocode_fail_count} ({geocode_fail_count/SAMPLE_SIZE*100:.1f}%)")
    print(f"\nSaved detailed results to {OUTPUT_CSV}")
    print("Check 'cleaned_address' column to see what was stripped, and")
    print("geocode_status='geocode_failed' rows for remaining data-quality issues.")


if __name__ == "__main__":
    main()