"""Exports tab: analysis summary and all downloadable artifacts."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from ..models import AnalysisResult
from ..storage import analysis_json_bytes, dataframe_to_csv_bytes, export_filename


def render(result: AnalysisResult) -> None:
    st.subheader("分析摘要")
    source = result.fetch.final_url if result.fetch is not None else result.source_name
    summary = pd.DataFrame(
        [
            ("页面标题", result.document.title),
            ("数据来源", source),
            ("分析模式", "在线 URL" if result.source_mode == "url" else "离线样例"),
            ("识别编码", f"{result.encoding}（{result.encoding_source}）"),
            ("分析时间", result.analyzed_at),
            ("分析耗时", f"{result.elapsed_ms} ms"),
            ("高频词选项", f"Top {result.options.top_n}，最小词长 {result.options.min_word_len}，内置停用词：{'开' if result.options.remove_stopwords else '关'}"),
        ],
        columns=["字段", "值"],
    )
    st.dataframe(summary, use_container_width=True, hide_index=True)

    st.subheader("清洗后正文")
    st.text_area(
        "清洗后正文（最多预览 5000 字符）",
        value=result.clean_text[:5000] or "（空）",
        height=220,
        disabled=True,
        key=f"clean_text_full_{result.analyzed_at}",
    )

    st.subheader("下载全部结果")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.download_button(
            "完整分析 JSON",
            data=analysis_json_bytes(result),
            file_name=export_filename(result, "analysis", "json"),
            mime="application/json",
            key="download_analysis_json",
            use_container_width=True,
        )
        st.download_button(
            "清洗文本 TXT",
            data=result.clean_text.encode("utf-8"),
            file_name=export_filename(result, "clean_text", "txt"),
            mime="text/plain",
            key="download_clean_text_full",
            use_container_width=True,
        )
        st.download_button(
            "原始 HTML",
            data=result.raw_bytes,
            file_name=export_filename(result, "raw", "html"),
            mime="text/html",
            key="download_raw_html",
            use_container_width=True,
        )
    with col2:
        st.download_button(
            "词频 CSV",
            data=dataframe_to_csv_bytes(result.word_freq),
            file_name=export_filename(result, "words", "csv"),
            mime="text/csv",
            key="download_words_full",
            use_container_width=True,
        )
        st.download_button(
            "段落指标 CSV",
            data=dataframe_to_csv_bytes(result.paragraphs),
            file_name=export_filename(result, "paragraphs", "csv"),
            mime="text/csv",
            key="download_paragraphs_full",
            use_container_width=True,
        )
    with col3:
        st.download_button(
            "链接 CSV",
            data=dataframe_to_csv_bytes(result.links),
            file_name=export_filename(result, "links", "csv"),
            mime="text/csv",
            key="download_links_full",
            use_container_width=True,
        )
        st.download_button(
            "图片 CSV",
            data=dataframe_to_csv_bytes(result.images),
            file_name=export_filename(result, "images", "csv"),
            mime="text/csv",
            key="download_images_full",
            use_container_width=True,
        )
    st.caption("CSV 使用 UTF-8 with BOM 编码，便于 Excel 直接打开中文；独立动态图表请在“动态图表”标签页生成并下载。")
