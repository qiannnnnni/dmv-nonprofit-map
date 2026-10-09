"""
Spatial search using GeoPandas: loads geocoded nonprofit coordinates into a
GeoDataFrame, converts a ZIP code into a reference point, calculates real
distances via a projected coordinate system, and returns organizations within
a chosen radius.

Requires: pip install geopandas shapely pyproj geopy pydeck

Usage: python nearby_search.py
"""

import re
from functools import lru_cache

import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point
from geopy.geocoders import Nominatim
from geopy.exc import GeopyError

GEOCODED_ORGS_CSV = "dc_nonprofits_geocoded_final.csv"

# WGS84: standard lat/lon in degrees, what GPS and most geocoders use
WGS84 = "EPSG:4326"

# A projected coordinate system in meters, appropriate for the DC/MD/VA area
# (UTM Zone 18N). EPSG:4326 measures in degrees, not real-world distance, so
# we reproject first to get accurate distances in meters, then convert to miles.
PROJECTED_CRS = "EPSG:32618"

METERS_PER_MILE = 1609.34

# How far apart (in degrees) to visually spread out organizations that share
# the same building/coordinates. DISPLAY ONLY: the real lat/lon (used for every
# distance calculation) is never touched.
JITTER_RADIUS_DEG = 0.00025  # roughly 25-30 meters

geolocator = Nominatim(user_agent="dmv_nonprofit_map_dcds_project", timeout=10)


class ZipLookupUnavailable(Exception):
    """The zip code lookup service could not be reached."""


def _add_jitter_for_display(df):
    """
    For organizations sharing (near-)identical coordinates, such as many orgs
    registered to the same shared mail-service address, spread them into a small
    circle around the true point for MAP DISPLAY ONLY. Adds lat_display and
    lon_display columns; the original lat/lon columns are left unchanged.
    """
    df = df.copy()
    key = df["lat"].round(5).astype(str) + "_" + df["lon"].round(5).astype(str)
    rank = df.groupby(key).cumcount()
    count = key.map(key.value_counts())

    angle = 2 * np.pi * rank / count.clip(lower=1)
    # Longitude degrees shrink with latitude, so adjust to keep the circle round.
    lon_scale = 1 / np.cos(np.radians(df["lat"]))

    has_dupes = count > 1
    df["lat_display"] = df["lat"] + np.where(has_dupes, JITTER_RADIUS_DEG * np.cos(angle), 0)
    df["lon_display"] = df["lon"] + np.where(
        has_dupes, JITTER_RADIUS_DEG * np.sin(angle) * lon_scale, 0
    )
    return df


def load_geodataframe(csv_path):
    """Load geocoded orgs into a GeoDataFrame."""
    df = pd.read_csv(csv_path)
    df = df.dropna(subset=["lat", "lon"]).copy()  # only rows that geocoded successfully
    df = _add_jitter_for_display(df)

    geometry = [Point(xy) for xy in zip(df["lon"], df["lat"])]  # Shapely wants (x=lon, y=lat)
    return gpd.GeoDataFrame(df, geometry=geometry, crs=WGS84)


@lru_cache(maxsize=512)
def _lookup_zip(zip_code):
    """
    Look up a zip code's (lat, lon). Cached so repeated reruns of the app (every
    click on a table row reruns the script) do not hit the geocoding service
    again. Returns None if the zip is not found. Service errors raise
    ZipLookupUnavailable, which lru_cache does not cache.
    """
    try:
        location = geolocator.geocode({"postalcode": zip_code, "country": "US"})
    except GeopyError as e:
        raise ZipLookupUnavailable(str(e)) from e
    if location is None:
        return None
    return (location.latitude, location.longitude)


def zip_to_point(zip_code):
    """Convert a ZIP code into a Shapely Point (WGS84 lon/lat). Raises ValueError with a
    friendly message when the zip is invalid or cannot be looked up."""
    zip_code = str(zip_code).strip()
    if not re.fullmatch(r"\d{5}", zip_code):
        raise ValueError("Please enter a 5-digit zip code.")

    try:
        coords = _lookup_zip(zip_code)
    except ZipLookupUnavailable:
        raise ValueError("We could not look up that zip code right now. Please try again in a moment.")

    if coords is None:
        raise ValueError(f"We could not find zip code {zip_code}. Please check it and try again.")
    return Point(coords[1], coords[0])


def find_nearby_orgs(zip_code, radius_miles, gdf):
    """
    Given a ZIP code and radius (in miles), return nearby orgs sorted by
    distance. Reprojects to a projected CRS first so distances are accurate
    real-world measurements, not raw lat/lon degree differences.
    """
    center_point = zip_to_point(zip_code)

    gdf_proj = gdf.to_crs(PROJECTED_CRS)
    center_proj = gpd.GeoDataFrame(geometry=[center_point], crs=WGS84).to_crs(PROJECTED_CRS).geometry.iloc[0]

    gdf_proj["distance_miles"] = gdf_proj.geometry.distance(center_proj) / METERS_PER_MILE

    nearby = gdf_proj[gdf_proj["distance_miles"] <= radius_miles].copy()
    nearby = nearby.sort_values("distance_miles")

    columns = ["name", "lat", "lon", "lat_display", "lon_display", "distance_miles"]
    if "focus_area" in nearby.columns:
        columns.insert(1, "focus_area")
    if "address" in nearby.columns:
        columns.insert(2, "address")
    if "ein" in nearby.columns:
        columns.insert(0, "ein")

    return nearby[columns].reset_index(drop=True), center_point


def make_map(nearby_df, center_point, output_html="nearby_map.html"):
    """Render a quick standalone map of nearby orgs (for testing outside Streamlit)."""
    import pydeck as pdk

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=nearby_df,
        get_position="[lon, lat]",
        get_radius=80,
        get_fill_color=[255, 99, 71, 180],
        pickable=True,
    )
    view_state = pdk.ViewState(latitude=center_point.y, longitude=center_point.x, zoom=12)
    tooltip = (
        {"text": "{name}\n{focus_area}"} if "focus_area" in nearby_df.columns
        else {"text": "{name}"}
    )
    deck = pdk.Deck(layers=[layer], initial_view_state=view_state, tooltip=tooltip)
    deck.to_html(output_html)
    print(f"\nMap saved to {output_html}. Open this file in your browser to view it")


if __name__ == "__main__":
    gdf = load_geodataframe(GEOCODED_ORGS_CSV)
    print(f"Loaded {len(gdf)} geocoded organizations into a GeoDataFrame (CRS: {gdf.crs})")

    test_zip = "20009"
    test_radius = 5  # miles

    print(f"\nSearching for nonprofits within {test_radius} miles of {test_zip}...\n")
    results, center_point = find_nearby_orgs(test_zip, test_radius, gdf)

    print(f"Found {len(results)} organizations:")
    print(results.head(25).to_string())

    make_map(results, center_point)
