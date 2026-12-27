from __future__ import annotations

import json

import streamlit.components.v1 as components

from lib import theme

_ECHARTS_CDN = "https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js"


def render(option: dict, *, height: int = 300) -> None:
    opt = json.dumps(option)
    html = f"""
    <style>html,body{{margin:0;padding:0;background:transparent;
      font-family:Inter,system-ui,sans-serif;}}</style>
    <div id="ec" style="width:100%;height:{height}px;"></div>
    <script src="{_ECHARTS_CDN}"></script>
    <script>
      (function(){{
        var el = document.getElementById('ec');
        var chart = echarts.init(el, null, {{renderer:'canvas'}});
        chart.setOption({opt});
        window.addEventListener('resize', function(){{ chart.resize(); }});
      }})();
    </script>
    """
    components.html(html, height=height)


def sunburst(nodes: list[dict]) -> dict:
    return {
        "color": theme.COLORWAY,
        "series": [{
            "type": "sunburst", "data": nodes,
            "radius": ["14%", "96%"], "sort": None,
            "emphasis": {"focus": "ancestor"},
            "itemStyle": {"borderColor": "#F7F6F2", "borderWidth": 2},
            "label": {"color": "#1B1F26", "fontSize": 12, "minAngle": 5,
                      "overflow": "truncate", "fontWeight": "500"},
            "levels": [
                {},
                {"r0": "14%", "r": "46%",
                 "label": {"rotate": 0, "fontSize": 14, "fontWeight": "bold",
                           "color": "#1B1F26", "textBorderColor": "#F7F6F2",
                           "textBorderWidth": 0.5}},
                {"r0": "46%", "r": "96%",
                 "label": {"rotate": 0, "align": "center",
                           "color": "#1B1F26", "fontSize": 12, "fontWeight": "500"},
                 "itemStyle": {"borderWidth": 1}},
            ],
        }],
    }


def gauge(value: float, *, label: str = "", vmax: float = 100.0,
          suffix: str = "%") -> dict:
    grad = {"type": "linear", "x": 0, "y": 0, "x2": 1, "y2": 0,
            "colorStops": [{"offset": 0, "color": theme.BRASS},
                           {"offset": 1, "color": theme.SIENNA}]}
    return {
        "series": [{
            "type": "gauge", "startAngle": 210, "endAngle": -30,
            "min": 0, "max": vmax,
            "progress": {"show": True, "width": 16, "roundCap": True,
                         "itemStyle": {"color": grad}},
            "axisLine": {"roundCap": True,
                         "lineStyle": {"width": 16, "color": [[1, "rgba(27,31,38,0.08)"]]}},
            "axisTick": {"show": False}, "splitLine": {"show": False},
            "axisLabel": {"show": False}, "pointer": {"show": False},
            "anchor": {"show": False},
            "title": {"offsetCenter": [0, "32%"], "fontSize": 13,
                      "color": theme.MUTED},
            "detail": {"valueAnimation": True, "offsetCenter": [0, "-6%"],
                       "fontSize": 38, "fontWeight": "bolder",
                       "formatter": "{value}" + suffix, "color": theme.INK},
            "data": [{"value": round(value, 1), "name": label}],
        }],
    }
