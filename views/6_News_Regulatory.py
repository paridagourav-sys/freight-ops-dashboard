"""News, regulation and public fuel prices."""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from xml.etree import ElementTree as ET

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
import yaml

from data import iocl_scraper
from lib import format as fmt
from lib import state, theme

theme.page_header("📰", "Live News & Regulatory Feed",
                  "Fuel prices, transport regulation, and logistics news - each "
                  "tagged with impact and the KPI it affects.")

SAMPLE = Path(__file__).resolve().parent.parent / "config" / "news_sample.yaml"

IMPACT_COLOR = {"High": theme.BAD, "Medium": theme.WARN, "Low": theme.GOOD}

_RSS = "https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
_REG_QUERY = ('("e-way bill" OR "axle load" OR FASTag OR "GST on freight" OR '
              '"emission norms" OR "driver hours" OR "transport regulation") '
              'India logistics')
_NEWS_QUERY = '(logistics OR freight OR "supply chain" OR "diesel price") India'

_KPI_RULES = [
    (("diesel", "fuel", "petrol", "crude", "opec"), ("High", "Fuel")),
    (("e-way", "eway", "permit", "border", "checkpost"), ("High", "TAT")),
    (("axle", "overload", "capacity", "gvw", "weight"), ("Medium", "Fill rate")),
    (("fastag", "toll", "detention", "dwell", "weighbridge"), ("Low", "Detention")),
    (("emission", "bs-vi", "bs6", "scrappage", "maintenance"), ("Medium", "Maintenance")),
    (("driver", "labour", "labor", "wage", "overtime", "strike"), ("High", "Labour/OT")),
    (("gst", "tax", "tariff", "levy", "cess"), ("Medium", "Cost-to-serve")),
]


def _classify(title: str) -> tuple[str, str]:
    t = title.lower()
    for keys, tag in _KPI_RULES:
        if any(k in t for k in keys):
            return tag
    return "Low", "Cost-to-serve"


def _fmt_date(raw: str) -> str:
    for fmt in ("%a, %d %b %Y %H:%M:%S %Z", "%a, %d %b %Y %H:%M:%S"):
        try:
            return dt.datetime.strptime(raw.strip(), fmt).date().isoformat()
        except (ValueError, AttributeError):
            continue
    return dt.date.today().isoformat()


def _fetch(query: str, limit: int = 6) -> list[dict]:
    url = _RSS.format(q=requests.utils.quote(query))
    resp = requests.get(url, timeout=6, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    out = []
    for it in root.findall(".//item")[:limit]:
        raw_title = (it.findtext("title") or "").strip()
        if not raw_title:
            continue
        title, _, tail = raw_title.rpartition(" - ")
        title = title or raw_title
        source = (it.findtext("source") or tail or "News").strip()
        impact, kpi = _classify(raw_title)
        out.append({"title": title, "source": source, "impact": impact,
                    "kpi": kpi, "date": _fmt_date(it.findtext("pubDate") or ""),
                    "link": (it.findtext("link") or "").strip(),
                    "body": f"Via {source}."})
    return out


@st.cache_data(ttl=1800, show_spinner=False)
def load_feed() -> dict:
    suffix = ""
    try:
        suffix = " " + st.secrets["news"]["query_suffix"]
    except Exception:
        pass
    try:
        regs = _fetch(_REG_QUERY + suffix)
        news = _fetch(_NEWS_QUERY + suffix)
        if not regs and not news:
            raise ValueError("empty live feed")
        return {"regulations": regs, "news": news,
                "_live": True,
                "_fetched": dt.datetime.now().strftime("%d %b %Y, %H:%M")}
    except Exception:
        data = yaml.safe_load(SAMPLE.read_text(encoding="utf-8"))
        data["_live"] = False
        return data


def _impact_tag(impact: str, kpi: str) -> str:
    color = IMPACT_COLOR.get(impact, "#6C7280")
    return (f"<span style='background:{color}1a;color:{color};padding:2px 8px;"
            f"border-radius:10px;font-size:0.72rem;font-weight:600'>"
            f"{impact} · {kpi}</span>")


st.subheader("⛽ Fuel-price ticker — IOCL official prices")

iocl_df, is_live, error_msg = iocl_scraper.load_iocl_prices()
iocl_df["date"] = pd.to_datetime(iocl_df["date"], errors="coerce")
iocl_df["price_per_l"] = pd.to_numeric(iocl_df["price_per_l"], errors="coerce")

latest_date = iocl_df["date"].max()
snapshot = iocl_df[iocl_df["date"] == latest_date].copy()

odisha_diesel = snapshot[(snapshot["state"] == "Odisha") &
                         (snapshot["fuel_type"] == "diesel")]["price_per_l"].mean()
odisha_petrol = snapshot[(snapshot["state"] == "Odisha") &
                         (snapshot["fuel_type"] == "petrol")]["price_per_l"].mean()
pan_india_diesel = snapshot[snapshot["fuel_type"] == "diesel"]["price_per_l"].mean()
pan_india_petrol = snapshot[snapshot["fuel_type"] == "petrol"]["price_per_l"].mean()

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Odisha Diesel", fmt.per_litre(odisha_diesel) if not pd.isna(odisha_diesel) else "N/A")
with col2:
    st.metric("Odisha Petrol", fmt.per_litre(odisha_petrol) if not pd.isna(odisha_petrol) else "N/A")
with col3:
    st.metric("Pan-India Diesel (avg)", fmt.per_litre(pan_india_diesel) if not pd.isna(pan_india_diesel) else "N/A")
with col4:
    st.metric("Pan-India Petrol (avg)", fmt.per_litre(pan_india_petrol) if not pd.isna(pan_india_petrol) else "N/A")

with st.expander("📊 Price by state (latest)", expanded=False):
    try:
        state_prices = (snapshot[snapshot["fuel_type"].isin(["diesel", "petrol"])]
                        .pivot_table(index="state", columns="fuel_type",
                                    values="price_per_l", aggfunc='first')
                        .sort_index())
        if not state_prices.empty:
            st.dataframe(state_prices.round(2), use_container_width=True,
                        help="Latest IOCL-published prices by state. CNG shows 0 where not available.")
        else:
            st.info("No state-level pricing data available.")
    except Exception as e:
        st.warning(f"Could not display state prices: {str(e)}")

with st.expander("🗺️ Regional comparison", expanded=False):
    if len(snapshot) > 0:
        region_prices = (snapshot[snapshot["fuel_type"] == "diesel"]
                        .groupby("region")["price_per_l"].mean()
                        .reset_index()
                        .sort_values("price_per_l", ascending=False))
        if not region_prices.empty:
            fig = px.bar(region_prices, x="region", y="price_per_l",
                        labels={"price_per_l": "₹/L", "region": "Region"},
                        title="Diesel prices by region")
            fig.update_layout(height=300, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No regional comparison available.")

st.divider()
feed = load_feed()

def _title_html(item: dict) -> str:
    link = item.get("link")
    style = "color:#1B1F26;font-weight:700;text-decoration:none"
    if link:
        return (f"<a href='{link}' target='_blank' rel='noopener' "
                f"style='{style}'>{item['title']} ↗</a>")
    return f"<span style='{style}'>{item['title']}</span>"


left, right = st.columns(2)
with left:
    st.subheader("📜 Regulation feed")
    for item in feed["regulations"]:
        st.markdown(
            f"{_title_html(item)}  \n{_impact_tag(item['impact'], item['kpi'])} "
            f"<span style='color:#6C7280;font-size:0.75rem'> · {item['date']}</span>"
            f"  \n<span style='color:#3A3F47'>{item.get('body','')}</span>",
            unsafe_allow_html=True)
        st.caption("↳ Affects **%s** - see Unit Economics page." % item["kpi"])
        st.markdown("---")

with right:
    st.subheader("🗞️ Curated logistics news")
    for item in feed["news"]:
        st.markdown(
            f"{_title_html(item)}  \n{_impact_tag(item['impact'], item['kpi'])} "
            f"<span style='color:#6C7280;font-size:0.75rem'> · {item['source']} "
            f"· {item['date']}</span>", unsafe_allow_html=True)
        st.markdown("---")

st.divider()

col1, col2 = st.columns(2)
with col1:
    if is_live:
        st.success(f"⛽ **Live IOCL prices** — Updated from official IOCL API, cached 1 hour. "
                   f"Last fetched {latest_date.strftime('%d %b %Y')}.")
    else:
        st.warning(f"⛽ **Offline IOCL feed** — Showing bundled reference prices. "
                   f"Error: {error_msg if error_msg else 'Network unavailable'}. "
                   f"Will reconnect automatically.")

with col2:
    if feed.get("_live"):
        st.success(f"📡 **Live news feed** — Google News RSS (logistics/freight/fuel/regulation), "
                   f"cached 30 min. Fetched {feed.get('_fetched','just now')}.")
    else:
        st.info("📡 **Offline news** — Showing sample items. Live fetch failed or no network.")
