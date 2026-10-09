"""
Shared UI building blocks for the map page: focus-area colors (kept consistent
between the filter, the legend and the map dots), the PyDeck map builder, the
color-coded filter, and the organization detail panel with lazy-loaded financials.
"""

import inspect
import math
from urllib.parse import quote_plus

import streamlit as st
import pydeck as pdk

from nearby_search import load_geodataframe
from org_financials import get_org_financials

GEOCODED_ORGS_CSV = "dc_nonprofits_geocoded_final.csv"

# The single source of truth for focus-area colors. Used by the filter, the
# legend AND the map dots, so a category always looks the same everywhere.
FOCUS_AREA_COLORS = {
    "Arts & Culture": [230, 126, 34],
    "Education": [52, 152, 219],
    "Environment": [39, 174, 96],
    "Animal Welfare": [155, 89, 182],
    "Health": [231, 76, 60],
    "Human Services": [235, 170, 10],
    "International": [26, 188, 156],
    "Public & Societal Benefit": [96, 125, 139],
    "Religion": [160, 82, 45],
    "Other": [150, 150, 150],
}
DEFAULT_COLOR = [150, 150, 150]
# A dark ring marks the selected organization. It is not a fill color, so it
# can never be confused with any focus area.
HIGHLIGHT_RING = [20, 30, 25, 255]


def _rgb(color_list):
    return ",".join(map(str, color_list))


def stretch(fn):
    """Return the right 'fill the container width' keyword for this Streamlit version."""
    params = inspect.signature(fn).parameters
    if "width" in params:
        return {"width": "stretch"}
    if "use_container_width" in params:
        return {"use_container_width": True}
    return {}


@st.cache_data
def get_data():
    return load_geodataframe(GEOCODED_ORGS_CSV)


def render_focus_area_filter(all_focus_areas):
    """
    Color-coded filter: each focus area gets a swatch matching its map color
    and a checkbox. Returns the list of checked focus areas (empty means all).
    """
    st.markdown("**Focus areas**")
    st.caption("Check one or more to filter. Leave all unchecked to show every category.")
    selected = []
    n_cols = 5
    for start in range(0, len(all_focus_areas), n_cols):
        row = all_focus_areas[start:start + n_cols]
        cols = st.columns(n_cols)
        for col, fa in zip(cols, row):
            color = FOCUS_AREA_COLORS.get(fa, DEFAULT_COLOR)
            with col:
                st.markdown(
                    f'<span class="swatch" style="background-color:rgb({_rgb(color)});"></span>'
                    f'<span class="swatch-label">{fa}</span>',
                    unsafe_allow_html=True,
                )
                if st.checkbox("Include", key=f"filter_{fa}", value=False, label_visibility="collapsed"):
                    selected.append(fa)
    return selected


def render_legend(focus_areas_present):
    swatches = "".join(
        f'<span class="legend-item">'
        f'<span class="swatch" style="background-color:rgb({_rgb(FOCUS_AREA_COLORS.get(fa, DEFAULT_COLOR))});"></span>'
        f'{fa}</span>'
        for fa in focus_areas_present
    )
    st.markdown(f'<div class="legend">{swatches}</div>', unsafe_allow_html=True)


def build_deck(results_df, center_point, radius_miles=3, selected_ein=None):
    df = results_df.copy()
    df["fill_color"] = df["focus_area"].map(FOCUS_AREA_COLORS).apply(
        lambda c: c if isinstance(c, list) else DEFAULT_COLOR
    )

    layers = [pdk.Layer(
        "ScatterplotLayer",
        id="orgs",
        data=df,
        get_position="[lon_display, lat_display]",
        get_radius=70,
        radius_min_pixels=3,
        radius_max_pixels=10,
        get_fill_color="fill_color",
        stroked=True,
        get_line_color=[255, 255, 255, 200],
        line_width_min_pixels=1,
        pickable=True,
    )]

    if selected_ein is not None:
        highlighted = df[df["ein"] == selected_ein]
        if len(highlighted):
            layers.append(pdk.Layer(
                "ScatterplotLayer",
                data=highlighted,
                get_position="[lon_display, lat_display]",
                get_radius=140,
                radius_min_pixels=11,
                radius_max_pixels=20,
                filled=True,
                get_fill_color=[255, 255, 255, 70],
                stroked=True,
                get_line_color=HIGHLIGHT_RING,
                line_width_min_pixels=3,
                pickable=False,
            ))

    # Zoom so the whole search radius sits comfortably in view.
    zoom = max(10.0, min(14.5, 14.2 - math.log2(max(radius_miles, 1))))
    view_state = pdk.ViewState(latitude=center_point.y, longitude=center_point.x, zoom=zoom)
    tooltip = {"text": "{name}\n{focus_area}\nClick for details"}
    return pdk.Deck(layers=layers, initial_view_state=view_state, tooltip=tooltip, map_style="light")


def render_deck(deck, height=680, key=None):
    """
    Show the map. When this Streamlit version supports clicking a dot (map selection),
    the click is stored in session_state[key] and the page reruns. Returns True if
    click selection is supported.
    """
    params = inspect.signature(st.pydeck_chart).parameters
    kwargs = {}
    if "height" in params:
        kwargs["height"] = height
    supports_click = "on_select" in params and key is not None
    if supports_click:
        kwargs.update(on_select="rerun", selection_mode="single-object", key=key)
    st.pydeck_chart(deck, **kwargs)
    return supports_click


def clicked_ein(map_key):
    """EIN of the dot most recently clicked on the map, or None."""
    state = st.session_state.get(map_key)
    if not state:
        return None
    try:
        objects = state["selection"]["objects"]
    except (KeyError, TypeError):
        return None
    for layer_objects in (objects or {}).values():
        if layer_objects:
            return layer_objects[0].get("ein")
    return None


def render_org_detail(ein, name, focus_area, distance_miles, address=None):
    """
    Organization detail panel. Leads with identity and helpful, non-financial facts
    (address, tenure, a Google search link, the actual Form 990), with financials
    tucked under an opt-in expander. The goal is helping someone discover and engage
    with a nearby nonprofit, not auditing it.
    """
    color = FOCUS_AREA_COLORS.get(focus_area, DEFAULT_COLOR)
    st.markdown(
        f'<div class="org-tag" style="background-color:rgb({_rgb(color)});">{focus_area}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(f"### {name}")
    st.caption(f"{distance_miles:.2f} miles from your search location")
    if address:
        st.write(f"📍 {address}")

    financials = get_org_financials(ein)

    ruling_date = financials.get("ruling_date")
    if ruling_date and len(str(ruling_date)) >= 4:
        st.write(f"🏛️ Tax-exempt since {str(ruling_date)[:4]}")

    st.markdown("**Learn more**")
    search_url = f"https://www.google.com/search?q={quote_plus(name + ' DC nonprofit')}"
    st.link_button("🔎 Search this organization on Google", search_url, **stretch(st.link_button))
    if financials.get("pdf_url"):
        st.link_button("📄 View the official Form 990 (PDF)", financials["pdf_url"], **stretch(st.link_button))

    with st.expander("💵 Financial transparency (from public IRS filings)"):
        if financials.get("error"):
            st.warning(f"Financial details unavailable: {financials['error']}")
            return

        tax_year = financials.get("tax_year")
        if tax_year:
            st.caption(f"Most recent available filing: tax year {tax_year}. "
                       f"This may not reflect current-year finances.")

        def fmt(value):
            return f"${value:,.0f}" if isinstance(value, (int, float)) else "Not reported"

        col1, col2 = st.columns(2)
        col1.metric("Total Revenue", fmt(financials.get("total_revenue")))
        col1.metric("Contributions & Grants", fmt(financials.get("contributions")))
        col1.metric("Total Assets", fmt(financials.get("total_assets")))
        col2.metric("Program Revenue", fmt(financials.get("program_revenue")))
        col2.metric("Total Expenses", fmt(financials.get("total_expenses")))
