from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def _click_button(at: AppTest, label: str) -> None:
    button = next(item for item in at.button if item.label == label)
    button.click().run()


def test_offline_sample_flow_renders_analysis_tabs():
    at = AppTest.from_file(str(APP_PATH), default_timeout=90)
    at.run()
    at.sidebar.radio[0].set_value("内置离线样例").run()
    _click_button(at, "开始分析")

    assert not at.exception
    result = at.session_state["result"]
    assert result is not None
    assert result.source_mode == "sample"
    assert result.stats["paragraph_count"] >= 5
    assert any("wl-metric-grid" in item.value for item in at.markdown)
    assert any("wl-title" in item.value for item in at.markdown)
    assert len(at.dataframe) >= 3  # 词频明细、段落指标表、链接明细（图片为空时不计）
    assert any(button.label == "生成可离线打开的独立 HTML" for button in at.button)
    assert any(area.label.startswith("清洗后正文") for area in at.text_area)


def test_invalid_url_shows_error_and_offline_fallback():
    at = AppTest.from_file(str(APP_PATH), default_timeout=90)
    at.run()
    at.sidebar.text_input[0].set_value("ftp://example.com/file").run()
    _click_button(at, "开始分析")

    assert not at.exception
    assert at.session_state["result"] is None
    assert at.session_state["error"] is not None
    assert any("wl-error-card" in item.value for item in at.markdown)

    _click_button(at, "改用离线样例继续演示")
    assert not at.exception
    assert at.session_state["result"] is not None
    assert at.session_state["result"].source_mode == "sample"
