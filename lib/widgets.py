from __future__ import annotations

import re

import streamlit as st

from lib.theme import BAD, GOOD, MUTED, PRIMARY, THEME, WARN

_LEDGER = THEME == "ledger"

if _LEDGER:
    _ACCENT = {"good": GOOD, "bad": BAD, "warn": WARN, "neutral": "transparent"}
    _TEXT = {"good": GOOD, "bad": BAD, "warn": WARN, "neutral": MUTED}
else:
    _ACCENT = {"good": GOOD, "bad": BAD, "warn": WARN, "neutral": "#6A6F7B"}
    _TEXT = {"good": "#3FBE7E", "bad": "#F08074", "warn": "#F0A93C",
             "neutral": MUTED}


def _esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace("'", "&#39;").replace('"', "&quot;"))


def kpi_card(label: str, value: str, *, delta: str | None = None,
             status: str = "neutral", sub: str | None = None,
             hero: bool = False, help: str | None = None) -> None:
    bar = _ACCENT.get(status, _ACCENT["neutral"])
    color = _TEXT.get(status, _TEXT["neutral"])
    delta_html = (f"<div class='kpi-delta' style='color:{color}'>{delta}</div>"
                  if delta else "")
    sub_html = f"<div class='kpi-sub'>{sub}</div>" if sub else ""
    klass = "kpi hero" if hero else "kpi"
    if help:
        _safe = _esc(help)
        card_title = f" title='{_safe}'"
        info_cue = (f" <span class='kpi-info' title='{_safe}' "
                    f"style='opacity:.5;font-weight:600;cursor:help'>ⓘ</span>")
    else:
        card_title, info_cue = "", ""
    st.markdown(
        f"<div class='{klass}' style='color:{bar}'{card_title}>"
        f"<div class='kpi-label'>{label}{info_cue}</div>"
        f"<div class='kpi-value'>{value}</div>"
        f"{delta_html}{sub_html}</div>",
        unsafe_allow_html=True,
    )


def status_pill(status: str) -> str:
    if _LEDGER:
        cfg = {
            "on-time": (GOOD, "rgba(30,122,70,.07)", "On-time"),
            "at-risk": (WARN, "rgba(154,106,0,.07)", "At-risk"),
            "delayed": (BAD, "rgba(179,38,30,.07)", "Delayed"),
        }.get(status, (MUTED, "rgba(27,31,38,.04)", status))
    else:
        cfg = {
            "on-time": ("#7FE0A8", "rgba(31,157,87,.18)", "On-time"),
            "at-risk": ("#F0C078", "rgba(235,140,0,.18)", "At-risk"),
            "delayed": ("#F08F84", "rgba(224,48,30,.20)", "Delayed"),
        }.get(status, ("#9AA0AC", "rgba(255,255,255,.08)", status))
    fg, bg, lbl = cfg
    return (f"<span class='pill' style='background:{bg};color:{fg}'>{lbl}</span>")


def pov_callout(problem: str, action: str, *, impact: str | None = None) -> None:
    if _LEDGER:
        diag_lbl, act_lbl, imp_lbl = ("Diagnosed cause", "Recommended action",
                                      "Business impact")
    else:
        diag_lbl, act_lbl, imp_lbl = ("⚠️ Diagnosed Cause",
                                      "✅ Recommended Action",
                                      "💼 Business Impact")
    impact_html = (f"""<div class='pov-impact'>
            <div class='pov-impact-label'>{imp_lbl}</div>
            <div class='pov-impact-text'>{impact}</div>
        </div>"""
                   if impact else "")
    st.markdown(
        f"""<div class='pov-card'>
            <div class='pov-diagnosis'>
                <div class='pov-section-label'>{diag_lbl}</div>
                <div class='pov-section-text'>{problem}</div>
            </div>
            <div class='pov-action'>
                <div class='pov-section-label'>{act_lbl}</div>
                <div class='pov-section-text'>{action}</div>
            </div>
            {impact_html}
        </div>""",
        unsafe_allow_html=True,
    )


def section(title: str, caption: str | None = None) -> None:
    st.subheader(title)
    if caption:
        st.caption(caption)


def takeaway(text: str, *, tone: str = "neutral") -> None:
    cls = tone if tone in {"good", "warn", "bad"} else ""
    html = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    st.markdown(
        f"<div class='takeaway {cls}'><span class='tk-ico'>👉</span>"
        f"<span>{html}</span></div>",
        unsafe_allow_html=True)


_GLOSSARY: list[tuple[str, str]] = [
    ("MT / K MT", "Metric tonnes of cargo. K MT = thousand tonnes (1 K MT = 1,000 MT)."),
    ("On-time", "Share of trips delivered within the promised time window."),
    ("TAT", "Turnaround time — hours from pickup to delivery on a trip."),
    ("SLA", "Service-level agreement — the delivery promise made to a customer."),
    ("Fleet utilization", "Share of trucks actually running vs sitting idle on an average day."),
    ("Idle vehicle-days", "Truck-days spent not moving (one truck idle one day = 1) — fixed cost, no revenue."),
    ("Backhaul", "Cargo found for the return leg so a truck doesn't run back empty."),
    ("Run-rate", "Current pace projected forward (e.g. tonnes/day × days) — indicative, not a forecast."),
    ("OMC", "Oil Marketing Company — your diesel supplier (IOCL, BPCL, HPCL)."),
    ("Concentration", "How much of the book rides on the single biggest customer. High = risky."),
    ("bps", "Basis points — 1 bps = 0.01% (100 bps = 1%). Used for small margin moves."),
    ("GGBS", "Ground-granulated blast-furnace slag — a common bulk cement-industry cargo."),
]


def modeled_notice(text: str | None = None) -> None:
    st.info(
        text or "**Modeled, not booked actuals.** The figures on this page are the "
        "optimization engine's *illustrative* upside on the active dataset — a "
        "planning estimate, not realised P&L.",
        icon="🧪")


def term_glossary(*, title: str = "📖 What do these terms mean?") -> None:
    with st.expander(title, expanded=False):
        st.markdown("\n".join(f"- **{t}** — {d}" for t, d in _GLOSSARY))


if _LEDGER:
    _MANIFEST_PILL = {
        "reached": ("rgba(30,122,70,.07)", "#1E7A46"),
        "inferred": ("rgba(30,122,70,.04)", "#4E8B66"),
        "enroute": ("rgba(35,76,106,.07)", "#234C6A"),
        "unknown": ("rgba(27,31,38,.04)", "#6C7280"),
        "paper": ("rgba(31,78,121,.07)", "#1F4E79"),
        "hired": ("rgba(126,90,110,.08)", "#7E5A6E"),
    }
else:
    _MANIFEST_PILL = {
        "reached": ("rgba(31,157,87,.18)", "#7FE0A8"),
        "inferred": ("rgba(31,157,87,.09)", "#5FAF85"),
        "enroute": ("rgba(235,140,0,.18)", "#F0C078"),
        "unknown": ("rgba(255,255,255,.08)", "#9AA0AC"),
        "paper": ("rgba(64,140,255,.16)", "#8AB8F0"),
        "hired": ("rgba(160,110,255,.16)", "#BDA0EC"),
    }


def manifest_summary(counts: dict[str, int]) -> None:
    labels = {"reached": "reached", "inferred": "reached (inferred)",
              "enroute": "en route", "unknown": "status n/a",
              "paper": "papers only", "hired": "hired truck"}
    parts = []
    for kind, n in counts.items():
        if not n:
            continue
        bg, fg = _MANIFEST_PILL.get(kind, _MANIFEST_PILL["unknown"])
        parts.append(f"<span class='manifest-badge' style='background:{bg};color:{fg}'>"
                     f"{n} {labels.get(kind, kind)}</span>")
    if parts:
        st.markdown(f"<div class='manifest-summary'>{''.join(parts)}</div>",
                     unsafe_allow_html=True)


def vehicle_manifest(rows: list[dict]) -> None:
    if not rows:
        st.markdown(
            "<div class='manifest'><div class='manifest-empty'>"
            "No trucks for this selection on the chosen day.</div></div>",
            unsafe_allow_html=True)
        return
    body = []
    for r in rows:
        bg, fg = _MANIFEST_PILL.get(r["status_kind"], _MANIFEST_PILL["unknown"])
        body.append(
            "<div class='manifest-row'>"
            f"<span class='manifest-plate'>{_esc(r['vehicle'])}</span>"
            f"<span class='manifest-client'>{_esc(r['client'])}</span>"
            f"<span class='manifest-km'>{_esc(r['km'])}</span>"
            f"<span class='pill' style='background:{bg};color:{fg}'>"
            f"{_esc(r['status_label'])}</span></div>")
    st.markdown(
        "<div class='manifest'>"
        "<div class='manifest-row header'><span>Vehicle</span><span>Client</span>"
        "<span style='text-align:right'>Distance</span><span>Status</span></div>"
        f"<div class='manifest-scroll'>{''.join(body)}</div></div>",
        unsafe_allow_html=True)


def fleet_split_bar(items: list[dict]) -> None:
    total = sum(i["count"] for i in items)
    if not total:
        return
    segs, keys = [], []
    for i in items:
        if not i["count"]:
            continue
        pct = 100 * i["count"] / total
        txt = str(i["count"]) if pct >= 5 else ""
        segs.append(f"<div class='fleetbar-seg' style='width:{pct:.2f}%;"
                    f"background:{i['hex']}' title='{_esc(i['label'])}: "
                    f"{i['count']} trucks ({pct:.0f}%)'>{txt}</div>")
        keys.append(f"<span class='fleetbar-key'><span class='fleetbar-dot' "
                    f"style='background:{i['hex']}'></span>"
                    f"{_esc(i['label'])} · {i['count']}</span>")
    st.markdown(f"<div class='fleetbar'>{''.join(segs)}</div>"
                f"<div class='fleetbar-legend'>{''.join(keys)}</div>",
                unsafe_allow_html=True)


def roll_call(rows: list[dict],
              headers: tuple[str, str, str, str] = ("Vehicle", "Doing",
                                                    "Detail", "Supervisor")) -> None:
    if not rows:
        st.markdown(
            "<div class='manifest rollcall'><div class='manifest-empty'>"
            "No trucks match this filter.</div></div>",
            unsafe_allow_html=True)
        return
    body = []
    for r in rows:
        body.append(
            "<div class='manifest-row'>"
            f"<span class='manifest-plate'>{_esc(r['vehicle'])}</span>"
            f"<span><span class='pill' style='background:{r['bg']};"
            f"color:{r['fg']}'>{_esc(r['doing'])}</span></span>"
            f"<span class='manifest-client'>{_esc(r['detail']) or '—'}</span>"
            f"<span class='manifest-client'>{_esc(r['supervisor']) or '—'}</span>"
            "</div>")
    _head = "".join(f"<span>{_esc(h)}</span>" for h in headers)
    st.markdown(
        "<div class='manifest rollcall'>"
        f"<div class='manifest-row header'>{_head}</div>"
        f"<div class='manifest-scroll'>{''.join(body)}</div></div>",
        unsafe_allow_html=True)


def data_table(df, *, show_index: bool = False, striped: bool = True) -> None:
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=not show_index,
        column_config={
            col: st.column_config.Column(width="medium")
            for col in df.columns
        },
    )
