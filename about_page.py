"""About This Map: how to use it, data coverage and limitations, sources and credits."""

import streamlit as st

st.markdown(
    '<div class="hero">'
    '<div class="hero-eyebrow">About</div>'
    '<div class="hero-title">About this map</div>'
    '<p>Where the data comes from, what it covers, and what it leaves out.</p>'
    '</div>',
    unsafe_allow_html=True,
)

with st.container(border=True):
    st.markdown(
        """
        ### How to use it

        1. Enter a DC zip code and choose a search radius.
        2. Optionally check one or more focus areas to narrow the results.
        3. Press Search, then select any organization in the list to see its details
           and where it sits on the map.
        """
    )

with st.container(border=True):
    st.markdown(
        """
        ### Data coverage

        This map covers **12,685 DC-based nonprofits**, of which **87.9% (11,152)**
        have been successfully placed on the map.

        The remaining 12% could not be mapped, and this is not random. Unmapped
        organizations cluster around a small number of downtown DC addresses that
        are used as shared mail-service drops (PO Boxes, private mailboxes) or as
        law-firm registered-agent addresses. They tend to be **smaller, newer, or
        fiscally sponsored organizations without their own office**, rather than
        organizations in any particular cause area.

        Organizations that only file the simplified Form 990-N are not included in
        the underlying data source.
        """
    )

with st.container(border=True):
    st.markdown(
        """
        ### Data sources

        - Nonprofit identity, focus area, and financial data: [ProPublica's Nonprofit
          Explorer](https://projects.propublica.org/nonprofits/), sourced from IRS
          Form 990 filings
        - Map locations: derived from ProPublica address data and geocoded with
          [Nominatim](https://nominatim.org/) and OpenStreetMap
        - Financial figures come from each organization's most recent available
          filing and may not reflect current-year finances
        """
    )

with st.container(border=True):
    st.markdown(
        """
        ### Credits

        Built by **Qianni** as part of the **Data Science DC (DSDC) Side Project
        Mentorship Program**, mentored by **Deepali Bidwai**.
        """
    )
