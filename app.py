"""
Entry point: app-wide config, global styling, and top navigation between the
Map and About pages.

Usage: streamlit run app.py
"""

import streamlit as st

st.set_page_config(page_title="DMV Nonprofit Map | DC", page_icon="🌿", layout="wide")

# When you have your own logo file, drop it in the project folder and
# uncomment the line below.
# st.logo("logo.png")

# Global look and feel. Kept as flush-left lines with no blank lines so
# Streamlit's markdown renderer treats it as one HTML block.
GLOBAL_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Inter:wght@400;500;600&display=swap');
.stApp { font-family: 'Inter', -apple-system, 'Segoe UI', sans-serif; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .hero-title { font-family: 'Fraunces', Georgia, serif; letter-spacing: -0.01em; color: #14452F; }
.block-container { padding-top: 2.5rem; padding-left: 2.5rem; padding-right: 2.5rem; max-width: 100%; }
footer { visibility: hidden; }
.hero { background: linear-gradient(135deg, #14452F 0%, #1E6B4A 60%, #2F8F63 100%); color: #ffffff; padding: 2.4rem 2.6rem; border-radius: 18px; margin-bottom: 1.25rem; }
.hero-eyebrow { text-transform: uppercase; letter-spacing: 0.16em; font-size: 0.78rem; font-weight: 600; opacity: 0.85; }
.hero .hero-title { color: #ffffff; font-size: 2.5rem; line-height: 1.15; font-weight: 700; margin: 0.4rem 0 0.6rem 0; }
.hero p { font-size: 1.05rem; max-width: 46rem; opacity: 0.92; margin: 0; color: #ffffff; }
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 14px; background-color: #ffffff; }
.stButton > button[kind="primary"] { border-radius: 999px; font-weight: 600; padding: 0.55rem 1.8rem; }
.swatch { display: inline-block; width: 11px; height: 11px; border-radius: 50%; margin-right: 7px; vertical-align: middle; }
.swatch-label { font-size: 0.88rem; vertical-align: middle; }
.legend { margin-top: 8px; }
.legend-item { display: inline-flex; align-items: center; margin-right: 18px; font-size: 0.85rem; }
.org-tag { display: inline-block; color: #ffffff; font-size: 0.75rem; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; padding: 0.2rem 0.7rem; border-radius: 999px; margin-bottom: 0.4rem; }
.site-footer { margin-top: 2.5rem; padding: 1.2rem 0; border-top: 1px solid #d9e2db; font-size: 0.85rem; color: #52645a; }
</style>"""
st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

pages = [
    st.Page("map_page.py", title="Map", icon="🗺️", default=True),
    st.Page("about_page.py", title="About This Map", icon="ℹ️"),
]
try:
    pg = st.navigation(pages, position="top")  # keeps the full page width for the map
except TypeError:
    pg = st.navigation(pages)  # older Streamlit versions: sidebar navigation
pg.run()

st.markdown(
    '<div class="site-footer">Built by Qianni, DSDC Side Project Mentorship Program, '
    'mentored by Deepali Bidwai. Nonprofit data courtesy of '
    '<a href="https://projects.propublica.org/nonprofits/" target="_blank">ProPublica Nonprofit Explorer</a>.</div>',
    unsafe_allow_html=True,
)
