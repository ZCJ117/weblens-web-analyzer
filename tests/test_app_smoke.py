from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_app_initial_render_has_no_exception():
    at = AppTest.from_file(str(APP_PATH), default_timeout=30)
    at.run()
    assert not at.exception
    assert any(button.label == "开始分析" for button in at.button)
    assert any(radio.label == "数据来源" for radio in at.sidebar.radio)
