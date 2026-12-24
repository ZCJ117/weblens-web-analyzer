"""Sidebar, result header, error card and tab orchestration."""
from __future__ import annotations

import re

import streamlit as st

from ..models import AnalysisOptions, AnalysisResult
from ..pipeline import DEFAULT_EXAMPLE_URL, list_samples
from . import dynamic as dynamic_tab
from . import exports as exports_tab
from . import links_images as links_tab
from . import overview as overview_tab
from . import structure as structure_tab
from . import words as words_tab
from .styles import error_card_html, result_header_html

# streamlit-echarts measures its iframe height only once on mount; charts mounted in
# inactive st.tabs panels stay 0px tall until this script syncs them to the rendered
# chart height. Static script, no user or scraped data is interpolated.
_ECHARTS_FRAME_FIX_HTML = """<script>
(function () {
  function fix() {
    document.querySelectorAll('iframe[title="streamlit_echarts.st_echarts"]').forEach(function (frame) {
      try {
        var root = frame.contentDocument && frame.contentDocument.getElementById("root");
        var chart = root && root.firstElementChild;
        if (!chart) { return; }
        var height = Math.ceil(chart.getBoundingClientRect().height);
        if (height <= 0 || frame.getAttribute("height") === String(height)) { return; }
        frame.setAttribute("height", String(height));
        frame.style.height = height + "px";
      } catch (err) {}
    });
  }
  fix();
  window.setTimeout(fix, 300);
  if (!window.__wlEchartsFrameObserver) {
    window.__wlEchartsFrameObserver = new MutationObserver(fix);
    window.__wlEchartsFrameObserver.observe(document.body, {
      subtree: true,
      childList: true,
      attributes: true,
      attributeFilter: ["class", "style", "hidden", "height"]
    });
  }
})();
</script>"""


def parse_custom_stopwords(raw: str) -> frozenset[str]:
    tokens = re.split(r"[\s,，、;；]+", raw or "")
    return frozenset(token.strip().lower() for token in tokens if token.strip())


def render_sidebar() -> tuple[bool, str, str, str, AnalysisOptions]:
    if "url_input" not in st.session_state:
        st.session_state["url_input"] = DEFAULT_EXAMPLE_URL

    with st.sidebar:
        st.markdown(
            '<div class="wl-brand">WebLens</div>'
            '<div class="wl-brand-sub">网页内容采集与可视化分析</div>',
            unsafe_allow_html=True,
        )
        st.caption("把一页网页，读成一张图。")
        mode_label = st.radio("数据来源", ["在线网址", "内置离线样例"], key="source_mode")
        url = ""
        sample_id = ""
        if mode_label == "在线网址":
            url = st.text_input(
                "网页 URL",
                key="url_input",
                placeholder="https://example.com/article",
                help="仅支持公开、无需登录、服务端输出的静态 HTML 页面。",
            )
        else:
            samples = list_samples()
            if samples:
                labels = {item["id"]: item["label"] for item in samples}
                ids = list(labels.keys())
                sample_id = st.selectbox(
                    "选择样例",
                    ids,
                    format_func=lambda value: labels[value],
                    key="sample_select",
                )
                st.caption("离线样例为项目自建内容，用于稳定演示与 GBK 编码测试。")
            else:
                st.warning("未找到内置离线样例。")

        with st.expander("分析参数", expanded=False):
            top_n = st.slider("高频词数量 Top N", min_value=10, max_value=30, value=15, step=1, key="top_n")
            min_word_len = st.slider("最小词长", min_value=1, max_value=3, value=2, step=1, key="min_word_len")
            remove_stopwords = st.toggle("过滤内置停用词", value=True, key="remove_stopwords")
            custom_raw = st.text_area(
                "自定义停用词",
                value="",
                placeholder="用空格或逗号分隔，例如：网页 示例",
                height=84,
                key="custom_stopwords",
            )

        clicked = st.button("开始分析", type="primary", use_container_width=True, key="analyze_button")
        if st.session_state.get("result") is not None:
            st.caption("当前结果可在“动态图表”标签页切换主题并生成独立 HTML。")
        st.divider()
        st.caption("安全边界：仅支持公开 http/https 的 80/443 端口，拦截内网与本机地址；不执行网页脚本。")

    mode = "sample" if mode_label == "内置离线样例" else "url"
    options = AnalysisOptions(
        top_n=top_n,
        min_word_len=min_word_len,
        remove_stopwords=remove_stopwords,
        custom_stopwords=parse_custom_stopwords(custom_raw),
    )
    return clicked, mode, url.strip(), sample_id, options


def render_error(message: str, suggestion: str = "") -> None:
    st.markdown(error_card_html(message, suggestion), unsafe_allow_html=True)


def render_result_header(result: AnalysisResult) -> None:
    source_label = "在线网页" if result.source_mode == "url" else "离线样例"
    mode_label = "在线 URL" if result.source_mode == "url" else "离线样例"
    source_uri = result.fetch.final_url if result.fetch is not None else result.source_name
    meta = (
        f"模式：{mode_label} · 来源：{source_uri} · 编码：{result.encoding}（{result.encoding_source}）"
        f" · 耗时：{result.elapsed_ms} ms · 警告：{len(result.warnings)} 条 · 分析时间：{result.analyzed_at}"
    )
    st.markdown(
        result_header_html(title=result.document.title, source_label=source_label, meta=meta),
        unsafe_allow_html=True,
    )
    for warning in result.warnings:
        st.warning(warning)


def render_result(result: AnalysisResult) -> None:
    render_result_header(result)
    st.html(_ECHARTS_FRAME_FIX_HTML, unsafe_allow_javascript=True)
    tabs = st.tabs(["页面总览", "词频分析", "篇章结构", "链接与图片", "动态图表", "数据与导出"])
    with tabs[0]:
        overview_tab.render(result)
    with tabs[1]:
        words_tab.render(result)
    with tabs[2]:
        structure_tab.render(result)
    with tabs[3]:
        links_tab.render(result)
    with tabs[4]:
        dynamic_tab.render(result)
    with tabs[5]:
        exports_tab.render(result)
