"""Structure tab: paragraph trends, Seaborn statistics and native Streamlit line chart."""
from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from streamlit_echarts import st_echarts

from ..charts.echarts_options import line_option
from ..charts.seaborn_charts import build_histogram, build_pairplot, build_regression, setup_chinese_font
from ..models import AnalysisResult
from ..storage import dataframe_to_csv_bytes, export_filename


def render(result: AnalysisResult) -> None:
    frame = result.paragraphs
    if setup_chinese_font() is None:
        st.warning("当前环境未检测到中文字体，Seaborn 图表标签已自动切换为英文，其余图表不受影响。")

    st.subheader("段落长度与有效词数")
    if frame.empty:
        st.info("没有段落指标可供展示。")
    else:
        st_echarts(line_option(frame), height="360px", key="echarts_structure_line")

    st.subheader("累计正文字符数")
    if frame.empty:
        st.info("没有段落指标可供展示。")
    else:
        cumulative = pd.DataFrame(
            {"段落": frame["序号"].tolist(), "累计字符数": frame["字符数"].cumsum().tolist()}
        )
        st.line_chart(cumulative, x="段落", y="累计字符数", height=260)

    st.subheader("段落长度分布")
    hist_fig = build_histogram(frame)
    if hist_fig is not None:
        st.pyplot(hist_fig, use_container_width=True)
        plt.close(hist_fig)
    else:
        st.info("没有足够数据绘制分布图。")

    st.subheader("段落长度与有效词数回归")
    regression = build_regression(frame)
    if regression is not None:
        fig, corr = regression
        st.caption(f"Pearson 相关系数 r = {corr:.3f}；仅表示当前页面段落内的线性相关程度，不代表因果关系；回归与成对关系图共用均匀抽样（最多 60 段）。")
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
    else:
        st.info("有效段落少于 3 个，或变量没有变化，已跳过回归图。")

    st.subheader("段落指标成对关系")
    pair_fig = build_pairplot(frame)
    if pair_fig is not None:
        st.caption("变量：字符数、句子数、平均句长、有效词数；最多均匀抽样 60 个段落。")
        st.pyplot(pair_fig, use_container_width=True)
        plt.close(pair_fig)
    else:
        st.info("有效段落不足或长度分组单一，已跳过成对关系图。")

    st.subheader("段落指标表")
    st.dataframe(frame, use_container_width=True, hide_index=True)
    st.download_button(
        "下载段落指标 CSV",
        data=dataframe_to_csv_bytes(frame),
        file_name=export_filename(result, "paragraphs", "csv"),
        mime="text/csv",
        key="download_paragraphs_csv",
    )
