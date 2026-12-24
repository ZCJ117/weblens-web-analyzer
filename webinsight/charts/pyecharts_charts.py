"""Offline-rendered word cloud and Pyecharts Timeline charts."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from pyecharts import options as opts
from pyecharts.charts import Bar, Timeline

VENDOR_DIR = Path(__file__).resolve().parent.parent / "assets" / "vendor"
ECHARTS_JS_PATH = VENDOR_DIR / "echarts.min.js"
WORDCLOUD_JS_PATH = VENDOR_DIR / "echarts-wordcloud.min.js"

THEME_STYLES: dict[str, dict[str, Any]] = {
    "LIGHT": {
        "label": "明亮",
        "colors": ["#0F766E", "#D97706", "#2563EB", "#BE123C", "#7C3AED", "#0891B2"],
        "background": "#FFFFFF",
        "text": "#1F2937",
        "axis": "#CBD5E1",
    },
    "DARK": {
        "label": "暗色",
        "colors": ["#5EEAD4", "#FDBA74", "#93C5FD", "#FDA4AF", "#C4B5FD", "#67E8F9"],
        "background": "#0F172A",
        "text": "#E2E8F0",
        "axis": "#334155",
    },
    "MACARONS": {
        "label": "马卡龙",
        "colors": ["#2EC7C9", "#B6A2DE", "#5AB1EF", "#FFB980", "#D87A80", "#8D98B3"],
        "background": "#FFFFFF",
        "text": "#374151",
        "axis": "#E5E7EB",
    },
    "CHALK": {
        "label": "粉笔",
        "colors": ["#F59E0B", "#3B82F6", "#10B981", "#EF4444", "#8B5CF6", "#EC4899"],
        "background": "#FFFDF5",
        "text": "#374151",
        "axis": "#E7E5E4",
    },
}

_REMOTE_SCRIPT_RE = re.compile(
    r'<script[^>]+src=["\'][^"\']*(?:echarts|pyecharts)[^"\']*["\'][^>]*>\s*</script>',
    re.IGNORECASE,
)
_RENDERED_OPTION_RE = re.compile(
    r"(?P<prefix>var option_(?P<id>[0-9A-Za-z]+) = )"
    r"(?P<json>.*?)"
    r"(?P<suffix>;\s*chart_(?P=id)\.setOption\(option_(?P=id)\);)",
    re.DOTALL,
)


def style_for(theme: str) -> dict[str, Any]:
    return THEME_STYLES.get(theme, THEME_STYLES["LIGHT"])


@lru_cache(maxsize=1)
def _vendor_echarts_js() -> str:
    return ECHARTS_JS_PATH.read_text(encoding="utf-8").replace("</script", "<\\/script")


@lru_cache(maxsize=1)
def _vendor_wordcloud_js() -> str:
    return WORDCLOUD_JS_PATH.read_text(encoding="utf-8").replace("</script", "<\\/script")


def _safe_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def _chart_page_html(scripts: list[str], option_json: str, theme: str, height: int) -> str:
    style = style_for(theme)
    script_blocks = "\n".join(f"<script>{body}</script>" for body in scripts)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; background: {style['background']}; overflow: hidden; }}
  #chart {{ width: 100%; height: {int(height)}px; }}
</style>
</head>
<body>
<div id="chart"></div>
{script_blocks}
<script>
(function () {{
  var el = document.getElementById('chart');
  if (!window.echarts) {{
    el.innerHTML = '<div style="padding:24px;color:#64748B;font-family:sans-serif;">图表脚本未能初始化。</div>';
    return;
  }}
  var chart = echarts.init(el);
  chart.setOption({option_json});
  window.addEventListener('resize', function () {{ chart.resize(); }});
}})();
</script>
</body>
</html>
"""


def _escape_rendered_option_json(html: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        return (
            match.group("prefix")
            + match.group("json").replace("</", "<\\/")
            + match.group("suffix")
        )

    return _RENDERED_OPTION_RE.sub(_replace, html)


def build_wordcloud_html(words: list[tuple[str, int]], theme: str = "LIGHT", height: int = 460) -> str:
    items = [(str(word), int(count)) for word, count in words if str(word).strip() and int(count) > 0]
    if not items:
        return '<div style="padding:24px;color:#64748B;font-family:sans-serif;">暂无可展示的词频数据。</div>'

    style = style_for(theme)
    data = [
        {
            "name": word,
            "value": count,
            "textStyle": {"color": style["colors"][index % len(style["colors"])]},
        }
        for index, (word, count) in enumerate(items)
    ]
    option = {
        "backgroundColor": style["background"],
        "tooltip": {"trigger": "item"},
        "toolbox": {
            "right": 12,
            "top": 8,
            "feature": {"saveAsImage": {"pixelRatio": 2, "name": "weblens_wordcloud"}},
        },
        "series": [
            {
                "type": "wordCloud",
                "shape": "circle",
                "left": "center",
                "top": "center",
                "width": "96%",
                "height": "92%",
                "sizeRange": [14, 52],
                "rotationRange": [-30, 30],
                "rotationStep": 15,
                "gridSize": 6,
                "drawOutOfBound": False,
                "textStyle": {
                    "fontFamily": "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif",
                    "fontWeight": "bold",
                },
                "emphasis": {"textStyle": {"textShadowBlur": 8, "textShadowColor": style["axis"]}},
                "data": data,
            }
        ],
    }
    return _chart_page_html(
        [_vendor_echarts_js(), _vendor_wordcloud_js()],
        _safe_json(option),
        theme,
        height,
    )


def build_timeline(timeline_words: dict[str, list[tuple[str, int]]], theme: str = "LIGHT") -> Timeline:
    style = style_for(theme)
    timeline = Timeline(
        init_opts=opts.InitOpts(
            width="100%",
            height="500px",
            bg_color=style["background"],
            page_title="WebLens 动态图表",
        )
    )
    timeline.add_schema(
        play_interval=1500,
        is_auto_play=False,
        is_timeline_show=True,
        is_inverse=False,
        linestyle_opts=opts.LineStyleOpts(color=style["axis"]),
        label_opts=opts.LabelOpts(color=style["text"]),
        checkpointstyle_opts=opts.TimelineCheckPointerStyle(color=style["colors"][0]),
        controlstyle_opts=opts.TimelineControlStyle(color=style["colors"][0], border_color=style["colors"][0]),
    )
    segments = {label: list(items) for label, items in timeline_words.items() if items}
    if not segments:
        segments = {"全文": [("暂无有效词", 0)]}

    for label, items in segments.items():
        top_items = list(items)[:10]
        words = [word for word, _ in top_items][::-1]
        values = [int(count) for _, count in top_items][::-1]
        bar = (
            Bar()
            .add_xaxis(words)
            .add_yaxis(
                "出现次数",
                values,
                category_gap="45%",
                label_opts=opts.LabelOpts(position="right", color=style["text"]),
            )
            .reversal_axis()
            .set_colors([style["colors"][0]])
            .set_global_opts(
                title_opts=opts.TitleOpts(
                    title=f"{label}高频词",
                    subtitle="Top 10",
                    pos_left="2%",
                    title_textstyle_opts=opts.TextStyleOpts(color=style["text"], font_size=15),
                    subtitle_textstyle_opts=opts.TextStyleOpts(color=style["axis"]),
                ),
                tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
                xaxis_opts=opts.AxisOpts(
                    name="次数",
                    axislabel_opts=opts.LabelOpts(color=style["text"]),
                    name_textstyle_opts=opts.TextStyleOpts(color=style["text"]),
                    splitline_opts=opts.SplitLineOpts(
                        is_show=True,
                        linestyle_opts=opts.LineStyleOpts(color=style["axis"], opacity=0.4),
                    ),
                ),
                yaxis_opts=opts.AxisOpts(
                    axislabel_opts=opts.LabelOpts(color=style["text"]),
                    axisline_opts=opts.AxisLineOpts(
                        linestyle_opts=opts.LineStyleOpts(color=style["axis"])
                    ),
                ),
                legend_opts=opts.LegendOpts(textstyle_opts=opts.TextStyleOpts(color=style["text"])),
                toolbox_opts=opts.ToolboxOpts(
                    is_show=True,
                    feature={
                        "saveAsImage": {
                            "title": "保存为图片",
                            "name": "weblens_timeline",
                            "pixelRatio": 2,
                        }
                    },
                ),
            )
        )
        timeline.add(bar, label)
    return timeline


def build_timeline_html(timeline: Timeline, theme: str = "LIGHT", height: int = 520) -> str:
    option_json = timeline.dump_options()
    if not isinstance(option_json, str):
        option_json = json.dumps(option_json, ensure_ascii=False)
    return _chart_page_html([_vendor_echarts_js()], option_json.replace("</", "<\\/"), theme, height)


def export_timeline_html(timeline: Timeline, output_path: Path, theme: str = "LIGHT") -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    timeline.render(str(output_path))
    html = output_path.read_text(encoding="utf-8")
    html = _escape_rendered_option_json(html)
    inline_echarts = f"<script>{_vendor_echarts_js()}</script>"
    html, replaced = _REMOTE_SCRIPT_RE.subn(lambda _match: inline_echarts, html)
    if replaced == 0:
        html = html.replace("</head>", inline_echarts + "</head>", 1)
    style = style_for(theme)
    style_tag = f"<style>html,body{{background:{style['background']};margin:0;}}</style>"
    html = html.replace("</head>", style_tag + "</head>", 1)
    output_path.write_text(html, encoding="utf-8")
    return output_path
