"""Pure ECharts option builders consumed by streamlit-echarts."""
from __future__ import annotations

from typing import Any

import pandas as pd
from streamlit_echarts import JsCode

from ..models import WaterfallStage

# Dataviz reference categorical palette: fixed slot order (CVD-safe adjacent
# pairs), validated on the light #FAF8F3 / #FFFFFF chart surface.
PALETTE = [
    "#257de0",
    "#f47230",
    "#00b894",
    "#f2a600",
    "#ee7fac",
    "#008a17",
    "#6a4ce2",
    "#ec4647",
]
TEXT_COLOR = "#1F2937"
MUTED_COLOR = "#475569"
GRID_COLOR = "#E2E8F0"
FONT_FAMILY = "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif"


def _js_function(code: str) -> str:
    """Return a single-line streamlit-echarts JsCode placeholder as a plain string.

    Raw JsCode objects are rejected by Streamlit's component JSON serialization,
    and streamlit-echarts' frontend only expands single-line placeholder strings.
    """
    flat = " ".join(line.strip() for line in code.strip().splitlines())
    return JsCode(flat).js_code


WATERFALL_TOOLTIP = _js_function(
    """
    function (params) {
      if (!params || !params.length) return '';
      var p = null;
      for (var i = 0; i < params.length; i++) {
        if (params[i].seriesName !== '占位') { p = params[i]; break; }
      }
      if (!p) return '';
      var d = p.data || {};
      if (d.kind === 'drop') {
        return p.name + '\\n减少 ' + d.removed + ' 个词元\\n剩余 ' + d.remaining + ' 个';
      }
      return p.name + '\\n共 ' + d.remaining + ' 个词元';
    }
    """
)

WORD_TOOLTIP = _js_function(
    """
    function (params) {
      if (!params || !params.length) return '';
      var p = params[0];
      var total = (p.data && p.data.total) || 0;
      var pct = total > 0 ? ((p.value / total) * 100).toFixed(2) : '0.00';
      return p.name + '\\n出现 ' + p.value + ' 次（占比 ' + pct + '%）';
    }
    """
)


def _base() -> dict[str, Any]:
    return {
        "color": list(PALETTE),
        "textStyle": {"fontFamily": FONT_FAMILY, "color": TEXT_COLOR},
        "animationDuration": 450,
    }


def waterfall_option(stages: list[WaterfallStage]) -> dict[str, Any]:
    names = [stage.name for stage in stages]
    placeholder: list[int] = []
    visible: list[dict[str, Any]] = []
    last_index = len(stages) - 1
    for index, stage in enumerate(stages):
        if index == 0:
            placeholder.append(0)
            visible.append(
                {
                    "value": stage.remaining,
                    "name": stage.name,
                    "removed": 0,
                    "remaining": stage.remaining,
                    "kind": "start",
                }
            )
        elif index == last_index:
            placeholder.append(0)
            visible.append(
                {
                    "value": stage.remaining,
                    "name": stage.name,
                    "removed": 0,
                    "remaining": stage.remaining,
                    "kind": "end",
                }
            )
        else:
            removed = abs(min(stage.delta, 0))
            placeholder.append(stage.remaining)
            visible.append(
                {
                    "value": removed,
                    "name": stage.name,
                    "removed": removed,
                    "remaining": stage.remaining,
                    "kind": "drop",
                    "itemStyle": {"color": PALETTE[1]},
                }
            )
    return {
        **_base(),
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "renderMode": "richText",
            "confine": True,
            "formatter": WATERFALL_TOOLTIP,
        },
        "grid": {"left": 20, "right": 24, "top": 24, "bottom": 16, "containLabel": True},
        "xAxis": {
            "type": "category",
            "data": names,
            "axisLabel": {"interval": 0, "color": TEXT_COLOR, "fontSize": 11},
            "axisLine": {"lineStyle": {"color": GRID_COLOR}},
            "axisTick": {"show": False},
        },
        "yAxis": {
            "type": "value",
            "name": "词元数",
            "nameTextStyle": {"color": MUTED_COLOR},
            "axisLabel": {"color": MUTED_COLOR},
            "splitLine": {"lineStyle": {"color": GRID_COLOR}},
        },
        "series": [
            {
                "name": "占位",
                "type": "bar",
                "stack": "total",
                "silent": True,
                "itemStyle": {"color": "transparent"},
                "emphasis": {"disabled": True},
                "data": placeholder,
            },
            {
                "name": "词元数",
                "type": "bar",
                "stack": "total",
                "barMaxWidth": 44,
                "itemStyle": {"color": PALETTE[0]},
                "data": visible,
            },
        ],
    }


def word_bar_option(words: list[tuple[str, int]], total_tokens: int) -> dict[str, Any]:
    names = [str(word) for word, _ in words]
    data = [{"value": int(count), "total": int(total_tokens)} for _, count in words]
    option: dict[str, Any] = {
        **_base(),
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "renderMode": "richText",
            "confine": True,
            "formatter": WORD_TOOLTIP,
        },
        "grid": {"left": 16, "right": 32, "top": 16, "bottom": 20, "containLabel": True},
        "xAxis": {
            "type": "value",
            "name": "次数",
            "nameTextStyle": {"color": MUTED_COLOR},
            "axisLabel": {"color": MUTED_COLOR},
            "splitLine": {"lineStyle": {"color": GRID_COLOR}},
        },
        "yAxis": {
            "type": "category",
            "data": names,
            "inverse": True,
            "axisLabel": {"color": TEXT_COLOR, "fontSize": 12},
            "axisLine": {"lineStyle": {"color": GRID_COLOR}},
            "axisTick": {"show": False},
        },
        "series": [
            {
                "name": "出现次数",
                "type": "bar",
                "barMaxWidth": 24,
                "itemStyle": {"color": PALETTE[0], "borderRadius": [0, 4, 4, 0]},
                "emphasis": {"itemStyle": {"color": PALETTE[1]}},
                "data": data,
            }
        ],
    }
    if len(words) > 20:
        option["dataZoom"] = [
            {"type": "inside", "yAxisIndex": 0, "start": 0, "end": 100, "zoomOnMouseWheel": False, "moveOnMouseWheel": True}
        ]
    return option


def line_option(paragraphs: pd.DataFrame) -> dict[str, Any]:
    if paragraphs is None or paragraphs.empty:
        indices: list[str] = []
        chars: list[int] = []
        words: list[int] = []
    else:
        indices = [str(value) for value in paragraphs["序号"].tolist()]
        chars = [int(value) for value in paragraphs["字符数"].tolist()]
        words = [int(value) for value in paragraphs["有效词数"].tolist()]
    return {
        **_base(),
        "tooltip": {"trigger": "axis"},
        "legend": {"data": ["字符数", "有效词数"], "top": 0, "textStyle": {"color": TEXT_COLOR}},
        "grid": {"left": 16, "right": 24, "top": 40, "bottom": 24, "containLabel": True},
        "xAxis": {
            "type": "category",
            "name": "段落",
            "data": indices,
            "axisLabel": {"color": MUTED_COLOR},
            "axisLine": {"lineStyle": {"color": GRID_COLOR}},
        },
        "yAxis": {
            "type": "value",
            "name": "数量",
            "nameTextStyle": {"color": MUTED_COLOR},
            "axisLabel": {"color": MUTED_COLOR},
            "splitLine": {"lineStyle": {"color": GRID_COLOR}},
        },
        "series": [
            {
                "name": "字符数",
                "type": "line",
                "smooth": False,
                "symbolSize": 6,
                "lineStyle": {"width": 2},
                "data": chars,
            },
            {
                "name": "有效词数",
                "type": "line",
                "smooth": False,
                "symbolSize": 6,
                "lineStyle": {"width": 2},
                "data": words,
            },
        ],
    }


def domain_pie_option(domains: pd.DataFrame) -> dict[str, Any]:
    if domains is None or domains.empty:
        data: list[dict[str, Any]] = []
    else:
        data = [
            {"name": str(row["域名"]), "value": int(row["数量"])}
            for _, row in domains.iterrows()
        ]
    return {
        **_base(),
        "tooltip": {
            "trigger": "item",
            "renderMode": "richText",
            "confine": True,
            "formatter": "{b}: {c} 个（{d}%）",
        },
        "legend": {"type": "scroll", "bottom": 0, "textStyle": {"color": TEXT_COLOR}},
        "series": [
            {
                "name": "链接域名",
                "type": "pie",
                "radius": ["34%", "62%"],
                "center": ["50%", "44%"],
                "avoidLabelOverlap": True,
                "itemStyle": {"borderColor": "#FFFFFF", "borderWidth": 2},
                "label": {"formatter": "{b}\n{d}%", "color": TEXT_COLOR},
                "emphasis": {"scale": True, "scaleSize": 6},
                "data": data,
            }
        ],
    }
