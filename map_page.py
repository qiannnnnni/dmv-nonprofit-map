"""Map page: search, then a map with a Google Maps style details panel beside it."""

import streamlit as st

from nearby_search import find_nearby_orgs
from map_components import (
    get_data, render_focus_area_filter, render_legend, build_deck, render_deck,
    clicked_ein, render_org_detail, stretch,
)

MAP_HEIGHT = 680


def selected_row_index(table_key):
    """Read which row is selected in the results table (set on the previous interaction)."""
    state = st.session_state.get(table_key)
    if not state:
        return None
    try:
        rows = state["selection"]["rows"]
    except (KeyError, TypeError):
        try:
            rows = state.selection.rows
        except AttributeError:
            rows = []
    return rows[0] if rows else None


def panel_container():
    """A fixed-height, scrollable bordered panel that lines up with the map."""
    try:
        return st.container(border=True, height=MAP_HEIGHT + 90)
    except TypeError:
        return st.container(border=True)


def main():
    st.markdown(
        '<div class="hero">'
        '<div class="hero-eyebrow">DMV Nonprofit Map</div>'
        '<div class="hero-title">Discover the nonprofits in your neighborhood</div>'
        '<p>Enter a DC zip code to see the organizations working near you, '
        'from the environment and education to health and the arts.</p>'
        '</div>',
        unsafe_allow_html=True,
    )

    gdf = get_data()
    all_focus_areas = sorted(gdf["focus_area"].dropna().unique().tolist())

    with st.container(border=True):
        c1, c2, c3 = st.columns([1, 2, 1], vertical_alignment="bottom")
        with c1:
            zip_code = st.text_input("Zip code", value="20009", max_chars=5)
        with c2:
            radius_miles = st.slider("Radius (miles)", min_value=1, max_value=10, value=3)
        with c3:
            search_clicked = st.button("Search", type="primary")
        selected_focus_areas = render_focus_area_filter(all_focus_areas)

    if search_clicked:
        st.session_state["last_search"] = (zip_code, radius_miles, tuple(selected_focus_areas))

    if "last_search" not in st.session_state:
        st.info("Enter a zip code and press Search to get started.")
        return

    zip_code, radius_miles, focus_filter = st.session_state["last_search"]

    try:
        results, center_point = find_nearby_orgs(zip_code, radius_miles, gdf)
    except ValueError as e:
        st.error(str(e))
        return

    if focus_filter:
        results = results[results["focus_area"].isin(focus_filter)].reset_index(drop=True)

    st.subheader(f"{len(results):,} organizations within {radius_miles} miles of {zip_code}")

    if results.empty:
        st.info("No organizations match this search. Try a larger radius or fewer filters.")
        return

    # Every new search gets fresh widget keys, which clears any earlier selection.
    sig = f"{zip_code}_{radius_miles}_{'-'.join(sorted(focus_filter))}"
    map_key = f"map_{sig}"
    table_key = f"results_table_{sig}"
    state_key = f"selected_{sig}"
    prev_key = f"prev_{sig}"

    # Selection can come from clicking a dot or from picking a row in the list.
    # Whichever changed most recently wins. Both widgets sit lower on the page, so
    # their state is read here, before they are drawn.
    map_ein = clicked_ein(map_key)
    idx = selected_row_index(table_key)
    table_ein = results.iloc[idx]["ein"] if idx is not None and idx < len(results) else None
    prev_map, prev_table = st.session_state.get(prev_key, (None, None))
    if map_ein != prev_map and map_ein is not None:
        st.session_state[state_key] = map_ein
    elif table_ein != prev_table and table_ein is not None:
        st.session_state[state_key] = table_ein
    st.session_state[prev_key] = (map_ein, table_ein)

    selected_ein = st.session_state.get(state_key)
    if selected_ein is not None and selected_ein not in set(results["ein"]):
        selected_ein = None

    map_col, panel_col = st.columns([5, 3], gap="medium")

    with map_col:
        with st.container(border=True):
            can_click = render_deck(
                build_deck(results, center_point, radius_miles, selected_ein),
                height=MAP_HEIGHT, key=map_key,
            )
            render_legend(sorted(results["focus_area"].dropna().unique().tolist()))

    with panel_col:
        with panel_container():
            if selected_ein is None:
                st.markdown("##### Organization details")
                if can_click:
                    st.write("Click any dot on the map, or pick a name from the list below the map, "
                             "to see that organization's details here.")
                else:
                    st.write("Pick a name from the list below the map to see its details here.")
            else:
                org = results[results["ein"] == selected_ein].iloc[0]
                render_org_detail(
                    org["ein"], org["name"], org["focus_area"], org["distance_miles"],
                    address=org.get("address"),
                )

    st.markdown("##### All organizations nearby")
    st.caption("Sorted by distance. Select a row to see its details in the panel beside the map.")
    st.dataframe(
        results[["name", "focus_area", "distance_miles"]].round({"distance_miles": 2}),
        hide_index=True,
        on_select="rerun",
        selection_mode="single-row",
        key=table_key,
        height=420,
        **stretch(st.dataframe),
    )


main()
