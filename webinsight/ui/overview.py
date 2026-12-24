"""Overview tab: KPI cards, page metadata, cleaning waterfall and top words."""
from __future__ import annotations

import streamlit as st
from streamlit_echarts import st_echarts

from ..charts.echarts_options import waterfall_option, word_bar_option
from ..models import AnalysisResult
from .styles import info_rows_html, metric_cards_html


def render(result: AnalysisResult) -> None:
    st.markdown(metric_cards_html(result.stats), unsafe_allow_html=True)
    source = result.fetch.final_url if result.fetch is not None else result.source_name
    st.markdown(
        info_rows_html(
            [
                ("页面标题", result.document.title),
                ("页面描述", result.document.description or "—"),
                ("来源", source),
                ("HTTP 状态", str(result.fetch.status_code) if result.fetch is not None else "离线样例（不联网）"),
                ("页面语言", result.document.lang or "未声明"),
                ("识别编码", f"{result.encoding}（来源：{result.encoding_source}）"),
                ("分析耗时", f"{result.elapsed_ms} ms"),
                ("警告", f"{len(result.warnings)} 条" if result.warnings else "无"),
            ]
        ),
        unsafe_allow_html=True,
    )

    st.subheader("文本清洗漏斗")
    st.caption("从 jieba 原始词元出发，依次展示停用词、自定义停用词、过短词与纯数字过滤后的词元数量。")
    st_echarts(waterfall_option(result.waterfall), height="360px", key="echarts_waterfall")

    st.subheader("高频词 Top 10")
    top_words = [
        (str(row["词语"]), int(row["次数"]))
        for _, row in result.word_freq.head(10).iterrows()
    ]
    if top_words:
        st_echarts(
            word_bar_option(top_words, int(result.stats["valid_word_count"])),
            height="380px",
            key="echarts_overview_top10",
        )
    else:
        st.info("当前没有有效词，可调整最小词长、停用词开关或自定义停用词后重新分析。")
