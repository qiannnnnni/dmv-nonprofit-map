"""
Lazy financial-detail lookup for a single organization, by EIN, from
ProPublica's Nonprofit Explorer API. Results are cached to a local JSON
file so the same organization is never fetched twice: fetch on click, not
upfront for every org.

Requires: pip install requests
"""

import requests
import json
import os

ORG_DETAIL_URL = "https://projects.propublica.org/nonprofits/api/v2/organizations/{ein}.json"
CACHE_FILE = "org_financials_cache.json"


def _load_cache():
    if not os.path.exists(CACHE_FILE):
        return {}
    try:
        with open(CACHE_FILE) as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}  # corrupted cache file: start fresh rather than crash


def _save_cache(cache):
    try:
        with open(CACHE_FILE, "w") as f:
            json.dump(cache, f)
    except IOError:
        pass  # caching is a nice-to-have, never let a write failure break the app


def get_org_financials(ein):
    """
    Returns a dict of financial fields for one organization, or a dict with
    an 'error' key if something went wrong (missing data, bad EIN, API
    down, etc.). The caller should always check for 'error' before displaying.
    """
    cache = _load_cache()
    ein_str = str(ein)

    if ein_str in cache:
        return cache[ein_str]

    try:
        response = requests.get(ORG_DETAIL_URL.format(ein=ein_str), timeout=10)
    except requests.RequestException as e:
        return {"error": f"Could not reach ProPublica's API: {e}"}

    if response.status_code != 200:
        result = {"error": f"No data available for this organization (status {response.status_code})"}
        cache[ein_str] = result
        _save_cache(cache)
        return result

    try:
        data = response.json()
    except ValueError:
        return {"error": "Received an unreadable response from ProPublica's API"}

    filings = data.get("filings_with_data", [])
    ruling_date = data.get("organization", {}).get("ruling_date")

    if not filings:
        result = {
            "error": "No financial filings available for this organization",
            "ruling_date": ruling_date,
            "pdf_url": None,
        }
        cache[ein_str] = result
        _save_cache(cache)
        return result

    # Filings are typically ordered most-recent-first
    latest = filings[0]

    result = {
        "tax_year": latest.get("tax_prd_yr"),
        "total_revenue": latest.get("totrevenue"),
        "contributions": latest.get("totcntrbgfts"),
        "program_revenue": latest.get("totprgmrevnue"),
        "total_expenses": latest.get("totfuncexpns"),
        "total_assets": latest.get("totassetsend"),
        "ruling_date": ruling_date,
        "pdf_url": latest.get("pdf_url"),
        "error": None,
    }

    cache[ein_str] = result
    _save_cache(cache)
    return result
