from __future__ import annotations

from datetime import date

from lib import theme


def build_html(title: str, subtitle: str,
               attention: list[str], rows: list[tuple[str, str]],
               footer: str = "") -> str:
    attn_html = "".join(f"<li>{b}</li>" for b in (attention or ["—"]))
    rows_html = "".join(
        f"<tr><td>{k}</td><td style='text-align:right;font-weight:600'>{v}</td></tr>"
        for k, v in rows)
    return f"""<!doctype html><html><head><meta charset='utf-8'>
<title>{title}</title><style>
body{{font-family:Inter,Arial,sans-serif;color:#1B1F26;background:#FFFFFF;
  max-width:820px;margin:24px auto;padding:0 20px}}
h1{{font-family:Georgia,'Times New Roman',serif;font-weight:500;color:#1B1F26;
  margin-bottom:2px;font-size:26px}}
h1::after{{content:"";display:block;width:34px;border-top:3px solid {theme.SIENNA};
  margin-top:8px}}
.sub{{color:#6C7280;font-size:13px}}
h2{{font-family:Georgia,'Times New Roman',serif;font-weight:500;font-size:16px;
  margin:22px 0 6px;border-bottom:3px double #1B1F26;padding-bottom:4px}}
table{{width:100%;border-collapse:collapse}}
td{{padding:7px 8px;border-bottom:1px solid #ECE8DF}}
td:last-child{{font-variant-numeric:tabular-nums}}
ul{{margin:6px 0;padding-left:20px}} li{{margin:5px 0}}
.ft{{color:#6C7280;font-size:11px;margin-top:24px}}
</style></head><body>
<h1>{title}</h1>
<div class='sub'>{subtitle} · generated {date.today().isoformat()}</div>
<h2>What needs attention</h2><ul>{attn_html}</ul>
<h2>Headline metrics</h2><table>{rows_html}</table>
<p class='ft'>{footer}</p>
</body></html>"""
