"""Use-case library."""
from __future__ import annotations

from pathlib import Path

import yaml
import streamlit as st

from lib import state, theme
from lib.format import rupees

theme.page_header("📚", "Use-Case Library",
                  "The exhaustive catalogue: input → math → algorithm → KPIs. "
                  "Driven by config - add cases without touching layout.")

CONFIG = Path(__file__).resolve().parent.parent / "config" / "use_cases.yaml"
cases = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))

results = {r.key: r for r in state.engine_results()}

live = sum(1 for c in cases if c.get("engine_key"))
documented = len(cases) - live

col_a, col_b, col_c = st.columns(3)
col_a.metric("Total use cases", len(cases))
col_b.metric("Live optimization models", live, delta="wired & running")
col_c.metric("Documented / ready to build", documented)

for c in cases:
    rkey = c.get("engine_key")
    is_live = rkey and rkey in results
    badge = ("<span class='uc-badge-live'>🟢 live model</span>"
             if is_live else "<span class='uc-badge-doc'>📄 documented</span>")
    header_html = (f"**{c['id']}. {c['name']}**")
    with st.expander(header_html):
        st.markdown(badge, unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**1 · Input source**\n\n{c['input']}")
            st.markdown(f"**3 · Algorithm(s)**\n\n{c['algorithms']}")
        with col2:
            st.markdown(f"**2 · Math (objective / model)**\n\n`{c['math']}`")
            kpis = "  ".join(f"`{k}`" for k in c["kpis"])
            st.markdown(f"**4 · KPIs moved**\n\n{kpis}")

        if rkey and rkey in results:
            r = results[rkey]
            st.divider()
            st.markdown("**Live result (current data)**")
            m = st.columns(3)
            m[0].metric("Baseline cost", rupees(r.baseline_cost))
            m[1].metric("Optimized cost", rupees(r.optimized_cost))
            m[2].metric("Saving", rupees(r.saving), delta=f"{r.saving_pct}%")
            if r.metrics:
                st.caption("Model metrics: " + " · ".join(
                    f"{k} = {v:,}" if isinstance(v, (int, float)) else f"{k} = {v}"
                    for k, v in list(r.metrics.items())[:6]))
            if r.note:
                st.caption(f"⚠ {r.note}")
