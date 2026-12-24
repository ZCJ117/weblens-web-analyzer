"""Streamlit entry point for WebLens."""
from __future__ import annotations

import streamlit as st

from webinsight.errors import WebLensError
from webinsight.pipeline import analyze_sample, analyze_url, list_samples
from webinsight.ui.layout import render_error, render_result, render_sidebar
from webinsight.ui.styles import inject_styles, landing_html


def _run_analysis(mode: str, url: str, sample_id: str, options):
    if mode == "sample":
        return analyze_sample(sample_id, options)
    return analyze_url(url, options)


def main() -> None:
    st.set_page_config(
        page_title="WebLens · 网页内容分析",
        page_icon="🔍",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_styles()
    clicked, mode, url, sample_id, options = render_sidebar()

    if clicked:
        spinner_text = "正在抓取、清洗并生成图表……" if mode == "url" else "正在分析离线样例……"
        with st.spinner(spinner_text):
            try:
                result = _run_analysis(mode, url, sample_id, options)
            except WebLensError as exc:
                st.session_state["result"] = None
                st.session_state["error"] = {"message": exc.message, "suggestion": exc.suggestion}
                st.session_state.pop("timeline_download", None)
            else:
                st.session_state["result"] = result
                st.session_state["error"] = None
                st.session_state.pop("timeline_download", None)

    error = st.session_state.get("error")
    result = st.session_state.get("result")
    if error:
        render_error(error["message"], error.get("suggestion", ""))
        samples = list_samples()
        if mode == "url" and samples:
            st.caption("也可以先用内置离线样例完成完整演示：")
            if st.button("改用离线样例继续演示", key="fallback_sample_button"):
                with st.spinner("正在分析离线样例……"):
                    try:
                        fallback = analyze_sample(samples[0]["id"], options)
                    except WebLensError as exc:
                        st.session_state["error"] = {"message": exc.message, "suggestion": exc.suggestion}
                    else:
                        st.session_state["result"] = fallback
                        st.session_state["error"] = None
                        st.session_state.pop("timeline_download", None)
                        st.rerun()
        return

    if result is not None:
        render_result(result)
    else:
        st.markdown(landing_html(), unsafe_allow_html=True)
        st.markdown(
            '<p class="wl-footer">WebLens · 软件系统开发实训课程项目 · 仅分析公开静态网页</p>',
            unsafe_allow_html=True,
        )


if __name__ == "__main__":
    main()
