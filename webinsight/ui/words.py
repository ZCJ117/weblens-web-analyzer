"""Word frequency tab: bar chart, ECharts word cloud, table and text preview."""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components
from streamlit_echarts import st_echarts

from ..charts.echarts_options import word_bar_option
from ..charts.pyecharts_charts import build_wordcloud_html
from ..models import AnalysisResult
from ..storage import dataframe_to_csv_bytes, export_filename


def render(result: AnalysisResult) -> None:
    top_n = result.options.top_n
    words = [
        (str(row["词语"]), int(row["次数"]))
        for _, row in result.word_freq.head(top_n).iterrows()
    ]
    total = int(result.stats["valid_word_count"])

    st.subheader(f"高频词 Top {top_n}")
    if words:
        height = max(360, 26 * len(words) + 90)
        st_echarts(word_bar_option(words, total), height=f"{height}px", key="echarts_words_bar")
    else:
        st.info("没有有效词。可以降低最小词长、关闭内置停用词过滤或减少自定义停用词后重新分析。")

    st.subheader("词云")
    st.caption("ECharts 词云扩展渲染，颜色循环使用当前主题色；可用右上角工具箱保存为图片。")
    if words:
        components.html(build_wordcloud_html(words, theme=result.options.theme), height=480, scrolling=False)
    else:
        st.info("暂无可用于词云的数据。")

    st.subheader("词频明细")
    st.dataframe(result.word_freq, use_container_width=True, hide_index=True)
    st.download_button(
        "下载词频 CSV",
        data=dataframe_to_csv_bytes(result.word_freq),
        file_name=export_filename(result, "words", "csv"),
        mime="text/csv",
        key="download_words_csv",
    )

    st.subheader("清洗后文本预览")
    st.text_area(
        "清洗文本（最多预览 5000 字符，完整文本请下载）",
        value=result.clean_text[:5000] or "（空）",
        height=220,
        disabled=True,
        key=f"clean_text_preview_{result.analyzed_at}",
    )
    st.download_button(
        "下载清洗文本 TXT",
        data=result.clean_text.encode("utf-8"),
        file_name=export_filename(result, "clean_text", "txt"),
        mime="text/plain",
        key="download_clean_text_txt",
    )
