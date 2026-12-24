"""Links and images tab: domain pie chart and detail tables."""
from __future__ import annotations

import streamlit as st
from streamlit_echarts import st_echarts

from ..charts.echarts_options import domain_pie_option
from ..models import AnalysisResult
from ..storage import dataframe_to_csv_bytes, export_filename


def render(result: AnalysisResult) -> None:
    st.subheader("链接域名分布")
    st.caption("按链接域名聚合；超过 6 个域名时其余合并为“其他”。")
    if result.domains.empty:
        st.info("该页面没有提取到可用的 http/https 链接。")
    else:
        st_echarts(domain_pie_option(result.domains), height="380px", key="echarts_domain_pie")

    st.subheader("链接明细")
    if result.links.empty:
        st.info("没有链接记录。")
    else:
        st.dataframe(result.links, use_container_width=True, hide_index=True)
    st.download_button(
        "下载链接 CSV",
        data=dataframe_to_csv_bytes(result.links),
        file_name=export_filename(result, "links", "csv"),
        mime="text/csv",
        key="download_links_csv",
    )

    st.subheader("图片明细")
    if result.images.empty:
        st.info("没有图片记录。")
    else:
        st.dataframe(result.images, use_container_width=True, hide_index=True)
    st.download_button(
        "下载图片 CSV",
        data=dataframe_to_csv_bytes(result.images),
        file_name=export_filename(result, "images", "csv"),
        mime="text/csv",
        key="download_images_csv",
    )
