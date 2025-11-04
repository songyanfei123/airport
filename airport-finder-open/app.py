import os
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Airport Finder (Open Data)", page_icon="🛫", layout="wide")

# ---------------- Password Gate ----------------
def check_password():
    """Simple password gate using Streamlit secrets or env var.
       Set APP_PASSWORD in Streamlit secrets or environment before deploying.
    """
    secret_pw = st.secrets.get("APP_PASSWORD", os.environ.get("APP_PASSWORD", ""))
    if not secret_pw:
        st.warning("No password configured. Set **APP_PASSWORD** in Streamlit Secrets to enable protection.")
        return True  # allow if not configured

    if "pw_ok" not in st.session_state:
        st.session_state.pw_ok = False

    if st.session_state.pw_ok:
        return True

    with st.sidebar:
        st.header("🔐 Sign in")
        password = st.text_input("Password", type="password")
        if st.button("Enter", use_container_width=True):
            if password == secret_pw:
                st.session_state.pw_ok = True
                st.experimental_rerun()
            else:
                st.error("Wrong password.")
    return False

if not check_password():
    st.stop()

# ---------------- Data Sources (Open) ----------------
AIRPORTS_URL = "https://ourairports.com/data/airports.csv"
COUNTRIES_URL = "https://ourairports.com/data/countries.csv"
REGIONS_URL = "https://ourairports.com/data/regions.csv"
RUNWAYS_URL = "https://ourairports.com/data/runways.csv"

@st.cache_data(show_spinner=True, ttl=60*60)
def load_csv(url: str) -> pd.DataFrame:
    df = pd.read_csv(url)
    return df

@st.cache_data(show_spinner=True, ttl=60*60)
def load_all():
    airports = load_csv(AIRPORTS_URL)
    countries = load_csv(COUNTRIES_URL)
    regions = load_csv(REGIONS_URL)
    runways = load_csv(RUNWAYS_URL)
    return airports, countries, regions, runways

airports, countries, regions, runways = load_all()

# Normalize useful columns
airports["municipality"] = airports["municipality"].fillna("")
airports["name"] = airports["name"].fillna("")
airports["iata_code"] = airports["iata_code"].fillna("")
airports["iso_country"] = airports["iso_country"].fillna("")
airports["iso_region"] = airports["iso_region"].fillna("")

# ---------------- Sidebar: Search ----------------
with st.sidebar:
    st.header("🔎 Search Airports")
    tab_mode = st.radio("Search mode", ["By city", "By airport"], horizontal=True)
    q = st.text_input("Keyword", value="Seoul" if tab_mode=="By city" else "Incheon")
    country_filter = st.text_input("Country (ISO code or name, optional)", value="")
    require_iata = st.checkbox("Only show with IATA code", value=False)
    only_large = st.checkbox("Only large/medium airports", value=True)
    per_page = st.select_slider("Results per page", options=[10, 20, 30, 50], value=20)
    page = st.number_input("Page", min_value=1, value=1, step=1)

def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    df2 = df.copy()
    if only_large:
        df2 = df2[df2["type"].isin(["large_airport", "medium_airport"])]
    if require_iata:
        df2 = df2[df2["iata_code"].str.len() > 0]
    # Country filter can be ISO code or country name
    if country_filter.strip():
        iso = country_filter.strip().upper()
        name = country_filter.strip().lower()
        match_iso = df2["iso_country"].str.upper() == iso
        # Map country name -> iso for convenience
        matched = countries[countries["name"].str.lower().str.contains(name)]
        iso_from_name = set(matched["code"].str.upper().tolist())
        match_name = df2["iso_country"].str.upper().isin(iso_from_name)
        df2 = df2[match_iso | match_name]
    return df2

def search_by_city(city_kw: str) -> pd.DataFrame:
    df = airports[airports["municipality"].str.contains(city_kw, case=False, na=False)]
    return apply_filters(df).sort_values(["municipality", "type", "name"])

def search_by_airport(name_kw: str) -> pd.DataFrame:
    df = airports[
        airports["name"].str.contains(name_kw, case=False, na=False) |
        airports["iata_code"].str.contains(name_kw, case=False, na=False) |
        airports["ident"].str.contains(name_kw, case=False, na=False)
    ]
    return apply_filters(df).sort_values(["municipality", "type", "name"])

st.title("🛫 Airport Finder — Open Data")
st.caption("Uses the **OurAirports** open datasets (no API key). Search by city or airport; view details, runways, and map.")

if tab_mode == "By city":
    results = search_by_city(q)
else:
    results = search_by_airport(q)

total = len(results)
st.write(f"Found **{total}** airports for “{q}”.")

# --------------- Pagination ---------------
start = (page-1) * per_page
end = start + per_page
page_df = results.iloc[start:end].reset_index(drop=True)

# --------------- Table/List Cards ---------------
def airport_card(row):
    c1, c2 = st.columns([1,2])
    with c1:
        st.markdown(f"### {row['iata_code'] or '—'} / {row['ident']}")
        st.caption(row["type"].replace("_", " ").title())
        st.write(f"**Name:** {row['name']}")
        st.write(f"**City:** {row['municipality'] or '—'}")
        st.write(f"**Country:** {row['iso_country']}")
        st.write(f"**Latitude:** {row['latitude_deg']:.4f}")
        st.write(f"**Longitude:** {row['longitude_deg']:.4f}")
        if not pd.isna(row.get("elevation_ft", None)):
            st.write(f"**Elevation:** {int(row['elevation_ft'])} ft")
        # Links
        if isinstance(row.get("wikipedia_link", None), str) and row["wikipedia_link"]:
            st.link_button("↗ Wikipedia", row["wikipedia_link"])
        if isinstance(row.get("home_link", None), str) and row["home_link"]:
            st.link_button("↗ Official site", row["home_link"])
    with c2:
        # Map pin
        st.map(pd.DataFrame([{"lat": row["latitude_deg"], "lon": row["longitude_deg"]}]), use_container_width=True)
        # Runways
        icao = row["ident"]
        rws = runways[(runways["airport_ident"] == icao)]
        with st.expander(f"Runways ({len(rws)})", expanded=False):
            if len(rws) == 0:
                st.info("No runway data available.")
            else:
                show_cols = ["le_ident","he_ident","length_ft","width_ft","surface","lighted"]
                show_cols = [c for c in show_cols if c in rws.columns]
                st.dataframe(rws[show_cols], use_container_width=True)

for _, row in page_df.iterrows():
    with st.container(border=True):
        airport_card(row)

# --------------- Download Results ---------------
st.download_button(
    "Download this page as CSV",
    page_df.to_csv(index=False).encode("utf-8"),
    file_name=f"airports_{tab_mode.replace(' ','_').lower()}_{q}.csv",
    mime="text/csv"
)

st.caption("Data: ourairports.com — airports, countries, regions, runways (Creative Commons CC0).")