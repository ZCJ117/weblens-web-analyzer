"""Dynamic tab: Pyecharts Timeline with selectable theme and standalone HTML export."""
from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from ..charts.pyecharts_charts import THEME_STYLES, build_timeline, build_timeline_html, export_timeline_html
from ..models import AnalysisResult, VALID_THEMES
from ..storage import export_filename

_THEME_ORDER = [key for key in VALID_THEMES if key in THEME_STYLES]


def render(result: AnalysisResult) -> None:
    st.subheader("开篇 / 中段 / 结尾高频词时间轴")
    st.caption("使用 Pyecharts Timeline 构建；切换主题后点击播放或拖动时间轴查看不同段落区段的高频词。")

    default_theme = result.options.theme if result.options.theme in _THEME_ORDER else _THEME_ORDER[0]
    theme = st.selectbox(
        "图表主题",
        _THEME_ORDER,
        index=_THEME_ORDER.index(default_theme),
        format_func=lambda key: f"{THEME_STYLES[key]['label']}（{key}）",
        key="dynamic_theme",
    )

    segments = result.timeline_words or {}
    if not any(segments.values()):
        st.info("没有有效词，暂时无法生成动态图表。")
        return

    timeline = build_timeline(segments, theme=theme)
    components.html(build_timeline_html(timeline, theme=theme), height=560, scrolling=False)

    digest = f"{result.analyzed_at}:{theme}"
    if st.button("生成可离线打开的独立 HTML", key="generate_timeline_html"):
        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_timeline_html(timeline, Path(temp_dir) / "timeline.html", theme=theme)
            st.session_state["timeline_download"] = {
                "key": digest,
                "data": exported.read_bytes(),
                "file_name": export_filename(result, "timeline", "html"),
            }

    download = st.session_state.get("timeline_download")
    if download and download.get("key") == digest:
        st.download_button(
            "下载 Pyecharts 独立 HTML",
            data=download["data"],
            file_name=download["file_name"],
            mime="text/html",
            key="download_timeline_html",
        )
        st.caption("下载文件已内联 ECharts 脚本，可离线双击打开，并支持拖动时间轴与切换三段数据。")
