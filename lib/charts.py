from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from lib import theme

_RAG_COLOR = {"good": theme.GOOD, "warn": theme.WARN, "bad": theme.BAD,
              "neutral": theme.NEUTRAL}


def bullet(value: float, target: float, *, higher_is_better: bool = True,
           status: str = "neutral", vmax: float | None = None,
           suffix: str = "%", height: int = 70) -> go.Figure:
    bar_color = _RAG_COLOR.get(status, theme.NEUTRAL)
    if vmax is None:
        vmax = max(value, target) * 1.25 or 1.0
    fig = go.Figure(go.Indicator(
        mode="number+gauge",
        value=value,
        number={"suffix": suffix, "font": {"size": 20, "color": theme.INK}},
        gauge={
            "shape": "bullet",
            "axis": {"range": [0, vmax], "tickwidth": 0, "tickcolor": theme.LINE},
            "bar": {"color": bar_color, "thickness": 0.55},
            "bgcolor": "rgba(0,0,0,0)",
            "borderwidth": 0,
            "steps": [{"range": [0, vmax],
                       "color": ("rgba(27,31,38,0.06)" if theme.THEME == "ledger"
                                 else "rgba(255,255,255,0.08)")}],
            "threshold": {"line": {"color": theme.INK, "width": 2.5},
                          "thickness": 0.85, "value": target},
        },
    ))
    fig.update_layout(height=height, margin=dict(t=8, b=8, l=10, r=14))
    return fig


def ontime_heatmap(trips: pd.DataFrame, *, top_n: int = 12,
                   height: int = 380) -> go.Figure | None:
    if trips.empty or "sector" not in trips or "punctuality" not in trips:
        return None
    t = trips.copy()
    t["day"] = t["date"].dt.strftime("%d %b")
    t["ontime"] = (t["punctuality"] == "On Time").astype(float)

    busiest = t["sector"].value_counts().head(top_n).index.tolist()
    t = t[t["sector"].isin(busiest)]
    if t.empty:
        return None

    day_order = (t.sort_values("date")["day"].drop_duplicates().tolist())
    pivot_pct = (t.pivot_table(index="sector", columns="day", values="ontime",
                               aggfunc="mean") * 100).reindex(columns=day_order)
    pivot_cnt = t.pivot_table(index="sector", columns="day", values="ontime",
                              aggfunc="count").reindex(columns=day_order)
    pivot_pct = pivot_pct.reindex(busiest)
    pivot_cnt = pivot_cnt.reindex(busiest)

    custom = pivot_cnt.values
    fig = go.Figure(go.Heatmap(
        z=pivot_pct.values, x=pivot_pct.columns.tolist(),
        y=pivot_pct.index.tolist(),
        customdata=custom,
        colorscale=[[0.0, theme.BAD], [0.6, theme.WARN], [0.85, theme.PWC_GOLD],
                    [1.0, theme.GOOD]],
        zmin=50, zmax=100,
        xgap=3, ygap=3,
        hovertemplate=("<b>%{y}</b><br>%{x}<br>On-time: %{z:.0f}%"
                       "<br>%{customdata} trip(s)<extra></extra>"),
        colorbar=dict(title="On-time %", thickness=12, len=0.7,
                      ticksuffix="%", outlinewidth=0),
    ))
    fig.update_layout(
        height=height, margin=dict(t=10, b=10, l=10, r=10),
        yaxis=dict(autorange="reversed", tickfont=dict(size=11)),
        xaxis=dict(side="top", tickfont=dict(size=11)),
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig
