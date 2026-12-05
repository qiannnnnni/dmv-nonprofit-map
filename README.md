# DMV Nonprofit Map

**Find the good work near you.** Type in a DC zip code and see the nonprofits around you on an interactive map, color-coded by focus area, with details one click away.

**Try it:** https://dmv-nonprofit-map.streamlit.app/

> The app runs on a free hosting plan and may be asleep if no one has visited recently. If you see a sleep screen, click the button to wake it. It takes under a minute.

<!-- OPTIONAL: add a demo GIF.
1. Upload demo_linkedin.gif to this repo inside a folder named docs, as docs/demo.gif
2. Delete the opening and closing comment markers around the image line below
![Demo of the map](docs/demo.gif)
-->

## What it does

- **Search by zip code and radius.** Pick a DC zip code and a distance in miles, and the map shows nearby organizations, sorted by real distance.
- **Filter by focus area.** Ten focus areas, each with its own color: Animal Welfare, Arts & Culture, Education, Environment, Health, Human Services, International, Public & Societal Benefit, Religion, and Other.
- **Click a dot to meet the organization.** A details panel shows who they are: focus area, distance, address, how long they have been tax-exempt, a link to search for them, and a link to their official Form 990.
- **Financials on request.** Revenue, contributions, expenses and assets from public IRS filings are tucked into an opt-in section, with the latest filing year clearly marked.

## Why it exists

Nonprofits are all around us, but most of us can name only a handful. This project started with a simple wish: finding a nonprofit close enough to home to volunteer with, network with, or get involved in regularly. The goal is to make it easier for community members and nonprofit organizations to find each other.

## How it works

1. **Pull** every DC nonprofit from [ProPublica's Nonprofit Explorer](https://projects.propublica.org/nonprofits/) API, which publishes data from IRS filings.
2. **Sort** the IRS category codes (NTEE) into ten plain-language focus areas.
3. **Locate** street addresses as map points using the free [Nominatim](https://nominatim.org/) geocoder and OpenStreetMap data.
4. **Search** with GeoPandas to measure real distances in miles from a zip code to each organization, and draw the results with PyDeck inside a Streamlit app.

**Built with:** Python, [GeoPandas](https://geopandas.org/), [PyDeck](https://deckgl.readthedocs.io/), [Streamlit](https://streamlit.io/), pandas.

## Data and its limits

- **Source:** public IRS filings (Forms 990, 990-EZ and 990-PF) as published by ProPublica Nonprofit Explorer. Please see ProPublica's data terms of use if you reuse the data.
- **Coverage:** as of **[MONTH YEAR the data was pulled]**, 12,685 nonprofits based in DC are in the dataset. 11,152 of them (about 88%) could be placed on the map.
- **The gap is not random.** The other 1,533 could not be mapped. Many list a PO box, private mailbox or registered agent address instead of a street address, and these tend to be smaller, newer or fiscally sponsored organizations. The map shows who is easy to find, not everyone who exists. A missing dot is not a sign an organization does not exist.
- **Small organizations may be missing.** Organizations that file only the Form 990-N postcard are not in ProPublica's data.
- **Data can be out of date.** Organizations move, rename or close. Financial figures come from each organization's latest available filing, and that year is shown.
- **A design choice:** the map shows who organizations are first, and financials only on request. It deliberately does not rank organizations by a program-spending ratio. The goal is to help people find and connect with organizations, not to audit them.

## Run it locally

```bash
git clone https://github.com/qiannnnnni/dmv-nonprofit-map.git
cd dmv-nonprofit-map
python -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app reads `dc_nonprofits_geocoded_final.csv` from the project folder.

## Project files

| File | What it does |
|---|---|
| `app.py` | Entry point and page setup |
| `map_page.py` | The search, map and details panel |
| `map_components.py` | Map layers, legend, filters and the details panel pieces |
| `nearby_search.py` | Zip code lookup and distance calculations |
| `org_financials.py` | Fetches financial details for one organization |
| `about_page.py` | The "About This Map" page |
| `pull_propublica_dmv.py`, `combine_raw_data.py` | Pull and combine the raw ProPublica data |
| `add_focus_area.py`, `fill_capped_categories.py` | Group category codes into focus areas |
| `geocode_pilot.py`, `geocode_full_dc.py`, `recheck_format_errors.py` | Turn addresses into map coordinates |
| `dc_nonprofits_geocoded_final.csv` | The final dataset the app uses |

## Feedback, corrections and removal requests

Ideas, bug reports and corrections are welcome. Open an issue on this repo, or reach me at qianni.huang2024@gmail.com.

If you represent an organization and want a listing corrected or removed, please get in touch. All information shown comes from public IRS filings.

## What is next

- Grow from DC to the full DMV (Maryland and Virginia)
- A built-in zip code table, so search never depends on a free lookup service
- Ward boundaries and other optional map layers
- More about how to get involved with each organization
- **Looking for partners and feedback.** If you work with a nonprofit, a community group or a local organization and want to collaborate, or if you have ideas on what would make the map more useful, I would love to hear from you.

## Acknowledgments

Built through the Data Science DC (DSDC) Side Project Mentorship Program. Thank you again to my mentor, Deepali Bidwai, for her guidance throughout, to Data Science DC and the program for the opportunity, and to ProPublica for making nonprofit data open.

## License

Code: MIT License, see the `LICENSE` file. Data comes from ProPublica Nonprofit Explorer and is subject to their terms.

Created by Qianni Huang.<img width="900" height="305" alt="demo" src="https://github.com/user-attachments/assets/70ae2ce2-a55e-4d38-9f51-566d3eed7e81" />
