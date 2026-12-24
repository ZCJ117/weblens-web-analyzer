"""Visual tokens, CSS injection and escaped HTML fragments."""
from __future__ import annotations

import html
from typing import Any, Iterable

import streamlit as st

_CSS = """
<style>
:root {
  --wl-paper: #FAF8F3;
  --wl-ink: #14213D;
  --wl-body: #1F2937;
  --wl-muted: #64748B;
  --wl-line: #E5E1D8;
  --wl-teal: #0F766E;
  --wl-amber: #D97706;
}
.stApp { background: var(--wl-paper); color: var(--wl-body); }
[data-testid="stSidebar"] { background: #F1EFE8; border-right: 1px solid var(--wl-line); }
.block-container { max-width: 1180px; padding-top: 2rem; padding-bottom: 4rem; }
.wl-brand { font-family: Georgia, "Noto Serif SC", "Songti SC", serif; font-size: 1.7rem; font-weight: 700; color: var(--wl-ink); letter-spacing: -0.02em; }
.wl-brand-sub { font-size: 0.8rem; color: var(--wl-muted); margin-bottom: 0.2rem; }
.wl-hero { background: #FFFFFF; border: 1px solid var(--wl-line); border-top: 3px solid var(--wl-teal); border-radius: 16px; padding: 3rem 2.5rem; box-shadow: 0 10px 30px rgba(20, 33, 61, 0.05); }
.wl-eyebrow { display: inline-block; font-size: 0.78rem; letter-spacing: 0.01em; color: var(--wl-teal); background: #E6F4F0; border-radius: 999px; padding: 0.28rem 0.72rem; font-weight: 700; }
.wl-hero h1 { font-family: Georgia, "Noto Serif SC", "Songti SC", serif; font-size: clamp(2rem, 4vw, 3.2rem); line-height: 1.15; color: var(--wl-ink); margin: 1rem 0 0.8rem; letter-spacing: -0.02em; }
.wl-lead { font-size: 1.02rem; color: #475569; max-width: 44rem; line-height: 1.8; }
.wl-feature-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 1.6rem; }
.wl-feature { background: var(--wl-paper); border: 1px solid var(--wl-line); border-radius: 14px; padding: 16px 18px; }
.wl-feature h3 { font-size: 0.95rem; margin: 0 0 0.35rem; color: var(--wl-ink); }
.wl-feature p { font-size: 0.82rem; color: var(--wl-muted); margin: 0; line-height: 1.6; }
.wl-result-head { margin-bottom: 1.1rem; }
.wl-title { font-family: Georgia, "Noto Serif SC", "Songti SC", serif; font-size: clamp(1.5rem, 2.6vw, 2.2rem); color: var(--wl-ink); margin: 0.55rem 0 0.35rem; line-height: 1.3; }
.wl-result-meta { color: var(--wl-muted); font-size: 0.82rem; line-height: 1.6; word-break: break-all; }
.wl-metric-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 12px; margin: 0.4rem 0 1.2rem; }
.wl-metric { background: #FFFFFF; border: 1px solid var(--wl-line); border-radius: 14px; padding: 14px 16px; box-shadow: 0 4px 16px rgba(20, 33, 61, 0.04); }
.wl-metric-label { font-size: 0.72rem; color: var(--wl-muted); letter-spacing: 0.04em; }
.wl-metric-value { font-size: 1.55rem; font-weight: 750; color: var(--wl-ink); font-variant-numeric: tabular-nums; margin: 0.25rem 0; }
.wl-metric-hint { font-size: 0.68rem; color: #94A3B8; line-height: 1.4; }
.wl-info-card { background: #FFFFFF; border: 1px solid var(--wl-line); border-radius: 14px; padding: 6px 18px; margin: 0.4rem 0 1.2rem; }
.wl-info-row { display: grid; grid-template-columns: 110px 1fr; gap: 12px; padding: 9px 0; border-bottom: 1px solid #F1EFE8; font-size: 0.84rem; }
.wl-info-row:last-child { border-bottom: none; }
.wl-info-key { color: var(--wl-muted); }
.wl-info-val { color: var(--wl-body); word-break: break-word; }
.wl-error-card { background: #FFF7ED; border: 1px solid #FED7AA; border-left: 5px solid var(--wl-amber); border-radius: 14px; padding: 1.2rem 1.4rem; margin: 1rem 0; }
.wl-error-title { font-weight: 700; color: #9A3412; margin-bottom: 0.35rem; }
.wl-error-message { margin: 0.25rem 0; color: #7C2D12; }
.wl-error-suggestion { margin: 0.35rem 0 0; color: #475569; font-size: 0.9rem; }
.wl-footer { text-align: center; color: #94A3B8; font-size: 0.78rem; margin-top: 2.5rem; }
div[data-testid="stTabs"] button { font-weight: 600; }
@media (max-width: 900px) {
  .wl-metric-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .wl-feature-grid { grid-template-columns: 1fr; }
  .wl-hero { padding: 2rem 1.4rem; }
}
@media (max-width: 560px) {
  .wl-metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
"""


def inject_styles() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def metric_cards_html(stats: dict[str, Any]) -> str:
    def fmt(key: str) -> str:
        return f"{int(stats.get(key, 0) or 0):,}"

    cards = [
        ("正文字符", fmt("char_count"), "去空白后的正文长度"),
        ("有效词", fmt("valid_word_count"), "清洗与过滤后词元"),
        ("段落", fmt("paragraph_count"), "识别出的正文块"),
        ("链接", fmt("link_count"), "去重后的页面链接"),
        ("图片", fmt("image_count"), "去重后的图片地址"),
        ("阅读时间", f"{fmt('reading_minutes')} 分钟", "按每分钟 400 字估算"),
    ]
    parts = [
        (
            '<div class="wl-metric">'
            f'<div class="wl-metric-label">{html.escape(label)}</div>'
            f'<div class="wl-metric-value">{html.escape(value)}</div>'
            f'<div class="wl-metric-hint">{html.escape(hint)}</div>'
            "</div>"
        )
        for label, value, hint in cards
    ]
    return '<div class="wl-metric-grid">' + "".join(parts) + "</div>"


def info_rows_html(rows: Iterable[tuple[str, str]]) -> str:
    parts = "".join(
        '<div class="wl-info-row">'
        f'<span class="wl-info-key">{html.escape(str(key))}</span>'
        f'<span class="wl-info-val">{html.escape(str(value))}</span>'
        "</div>"
        for key, value in rows
    )
    return f'<div class="wl-info-card">{parts}</div>'


def result_header_html(*, title: str, source_label: str, meta: str) -> str:
    return (
        '<header class="wl-result-head">'
        f'<div class="wl-eyebrow">{html.escape(source_label)}</div>'
        f'<h1 class="wl-title">{html.escape(title)}</h1>'
        f'<div class="wl-result-meta">{html.escape(meta)}</div>'
        "</header>"
    )


def error_card_html(message: str, suggestion: str = "") -> str:
    suggestion_html = (
        f'<p class="wl-error-suggestion">建议：{html.escape(suggestion)}</p>' if suggestion else ""
    )
    return (
        '<div class="wl-error-card" role="alert">'
        '<div class="wl-error-title">无法完成分析</div>'
        f'<p class="wl-error-message">{html.escape(message)}</p>'
        f"{suggestion_html}"
        "</div>"
    )


def landing_html() -> str:
    return """
<section class="wl-hero">
  <div class="wl-eyebrow">WebLens · 软件系统开发实训</div>
  <h1>把一页网页，读成一张图。</h1>
  <p class="wl-lead">输入一个公开网页地址，WebLens 会完成抓取、编码识别、正文抽取、中文分词与多维可视化，并允许你把清洗文本、结构化数据和动态图表完整导出。</p>
  <div class="wl-feature-grid">
    <div class="wl-feature"><h3>抓取与编码</h3><p>requests 流式抓取、逐跳 URL 安全校验，结合响应头、meta、BOM 与 chardet 自动识别编码。</p></div>
    <div class="wl-feature"><h3>清洗与词频</h3><p>BeautifulSoup 提取正文、段落、链接和图片；正则、停用词与 jieba 分词生成可解释的词频漏斗。</p></div>
    <div class="wl-feature"><h3>多引擎可视化</h3><p>streamlit-echarts、Seaborn、Streamlit 原生图表与 Pyecharts 动态时间轴覆盖课程全部图表要求。</p></div>
  </div>
</section>
"""
