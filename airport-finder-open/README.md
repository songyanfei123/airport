# Airport Finder (Streamlit + OurAirports Open Data)

A password-gated Streamlit app to look up airport information by **city** or **airport name/code** using the open **OurAirports** datasets (no API key).

## Features
- Password gate via `APP_PASSWORD` (Streamlit Secrets or env var)
- Search by city or airport (name / IATA / ICAO)
- Filters: only large/medium airports, only entries with IATA
- Details: coordinates, elevation, type, links (Wikipedia / official site)
- Runways table (length, width, surface, lighting)
- Map pin for each result
- Pagination and CSV download

## Run Locally
```bash
pip install -r requirements.txt
export APP_PASSWORD="your_password"   # Windows: set APP_PASSWORD=your_password
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Push this folder to a GitHub repo.
2. In Streamlit Cloud, set **Main file path** to `app.py`.
3. In **Advanced settings → Secrets**, add:
```
APP_PASSWORD = "your_password"
```
4. Deploy.

## Data Sources (Open)
- Airports: https://ourairports.com/data/airports.csv
- Countries: https://ourairports.com/data/countries.csv
- Regions: https://ourairports.com/data/regions.csv
- Runways: https://ourairports.com/data/runways.csv

(Loaded at runtime; no API key required.)