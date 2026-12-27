from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

_IOCL_API = "https://iocl.com/products/retail-fuels-pricing"
_IOCL_API_ALT = "https://www.iocl.com/products/Retail-Fuels-Pricing"

DUMMY_IOCL_PRICES = [
    {"state": "Odisha", "region": "Odisha", "fuel_type": "diesel", "price_per_l": 94.85, "date": "2026-06-18"},
    {"state": "Odisha", "region": "Odisha", "fuel_type": "petrol", "price_per_l": 104.52, "date": "2026-06-18"},
    {"state": "Odisha", "region": "Odisha", "fuel_type": "cng", "price_per_l": 0.0, "date": "2026-06-18"},
    {"state": "Maharashtra", "region": "West", "fuel_type": "diesel", "price_per_l": 92.80, "date": "2026-06-18"},
    {"state": "Maharashtra", "region": "West", "fuel_type": "petrol", "price_per_l": 102.48, "date": "2026-06-18"},
    {"state": "Maharashtra", "region": "West", "fuel_type": "cng", "price_per_l": 75.50, "date": "2026-06-18"},
    {"state": "Chhattisgarh", "region": "Central", "fuel_type": "diesel", "price_per_l": 93.42, "date": "2026-06-18"},
    {"state": "Chhattisgarh", "region": "Central", "fuel_type": "petrol", "price_per_l": 103.25, "date": "2026-06-18"},
    {"state": "Chhattisgarh", "region": "Central", "fuel_type": "cng", "price_per_l": 0.0, "date": "2026-06-18"},
    {"state": "Jharkhand", "region": "East", "fuel_type": "diesel", "price_per_l": 92.65, "date": "2026-06-18"},
    {"state": "Jharkhand", "region": "East", "fuel_type": "petrol", "price_per_l": 102.40, "date": "2026-06-18"},
    {"state": "Jharkhand", "region": "East", "fuel_type": "cng", "price_per_l": 0.0, "date": "2026-06-18"},
    {"state": "Karnataka", "region": "South", "fuel_type": "diesel", "price_per_l": 92.20, "date": "2026-06-18"},
    {"state": "Karnataka", "region": "South", "fuel_type": "petrol", "price_per_l": 101.85, "date": "2026-06-18"},
    {"state": "Karnataka", "region": "South", "fuel_type": "cng", "price_per_l": 0.0, "date": "2026-06-18"},
    {"state": "Tamil Nadu", "region": "South", "fuel_type": "diesel", "price_per_l": 92.15, "date": "2026-06-18"},
    {"state": "Tamil Nadu", "region": "South", "fuel_type": "petrol", "price_per_l": 101.75, "date": "2026-06-18"},
    {"state": "Tamil Nadu", "region": "South", "fuel_type": "cng", "price_per_l": 0.0, "date": "2026-06-18"},
]

STATE_TO_REGION = {
    "Odisha": "Odisha",
    "Andhra Pradesh": "South",
    "Telangana": "South",
    "Karnataka": "South",
    "Tamil Nadu": "South",
    "Kerala": "South",
    "Maharashtra": "West",
    "Gujarat": "West",
    "Rajasthan": "West",
    "Goa": "West",
    "Uttar Pradesh": "North",
    "Delhi": "North",
    "Haryana": "North",
    "Punjab": "North",
    "Himachal Pradesh": "North",
    "Jammu & Kashmir": "North",
    "Madhya Pradesh": "Central",
    "Chhattisgarh": "Central",
    "Jharkhand": "East",
    "Bihar": "East",
    "West Bengal": "East",
    "Assam": "NorthEast",
    "Meghalaya": "NorthEast",
    "Nagaland": "NorthEast",
    "Tripura": "NorthEast",
}


class IOCLScraperError(RuntimeError):
    pass


def _fetch_iocl_api() -> list[dict]:
    try:
        urls = [_IOCL_API, _IOCL_API_ALT]
        resp = None

        for url in urls:
            try:
                resp = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                if resp.status_code == 200:
                    break
            except requests.RequestException:
                continue

        if resp is None or resp.status_code != 200:
            raise IOCLScraperError("Could not reach IOCL fuel pricing page")

        content = resp.text
        rows = []
        today = dt.date.today().isoformat()

        try:
            import re
            json_patterns = [
                r'"prices"\s*:\s*(\{[^}]+\})',
                r'"states"\s*:\s*(\[[^\]]+\])',
                r'var.*?prices\s*=\s*({.*?});',
            ]

            for pattern in json_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                if matches:
                    for match in matches:
                        try:
                            data = json.loads(match)
                            if data:
                                for state, fuels in data.items():
                                    if isinstance(fuels, dict):
                                        for ftype, price in fuels.items():
                                            rows.append({
                                                "state": state.title(),
                                                "region": STATE_TO_REGION.get(state.title(), "Other"),
                                                "fuel_type": ftype.lower(),
                                                "price_per_l": float(price) if price else 0.0,
                                                "date": today,
                                            })
                        except (json.JSONDecodeError, ValueError):
                            continue

            if rows:
                return rows
        except Exception as e:
            pass

        raise IOCLScraperError("Could not extract fuel prices from IOCL page")

    except requests.RequestException as e:
        raise IOCLScraperError(f"Network error fetching IOCL prices: {e}")
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        raise IOCLScraperError(f"Failed to parse IOCL response: {e}")


@st.cache_data(ttl=3600, show_spinner=False)
def load_iocl_prices() -> tuple[pd.DataFrame, bool, str | None]:
    try:
        rows = _fetch_iocl_api()
        df = pd.DataFrame(rows)
        fetched_time = dt.datetime.now().strftime("%d %b %Y, %H:%M")
        return df, True, None
    except IOCLScraperError as e:
        error = str(e)
        df = pd.DataFrame(DUMMY_IOCL_PRICES)
        return df, False, error
    except Exception as e:
        error = f"Unexpected error: {e}"
        df = pd.DataFrame(DUMMY_IOCL_PRICES)
        return df, False, error


def get_regional_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame()

    latest_date = df["date"].max()
    df_latest = df[df["date"] == latest_date]

    summary = (df_latest
               .groupby(["region", "fuel_type"])["price_per_l"]
               .mean()
               .reset_index()
               .rename(columns={"price_per_l": "avg_price"}))

    return summary


if __name__ == "__main__":
    df, is_live, err = load_iocl_prices()
    print(f"Live: {is_live}, Error: {err}")
    print(df.head(10))
    print("\nRegional summary:")
    print(get_regional_summary(df))
