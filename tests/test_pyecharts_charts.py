import json
import re

from webinsight.charts.pyecharts_charts import (
    THEME_STYLES,
    build_timeline,
    build_timeline_html,
    build_wordcloud_html,
    export_timeline_html,
)

WORDS = {
    "开篇": [("阅读", 5), ("城市", 3)],
    "中段": [("公园", 4), ("社区", 2)],
    "结尾": [("市民", 3), ("活动", 2)],
}
REMOTE_SCRIPT_RE = re.compile(r'<script[^>]+src=["\']https?://', re.IGNORECASE)


def test_theme_styles_cover_four_distinct_themes():
    assert set(THEME_STYLES) == {"LIGHT", "DARK", "MACARONS", "CHALK"}
    assert len({tuple(style["colors"]) for style in THEME_STYLES.values()}) == 4
    assert len({style["background"] for style in THEME_STYLES.values()}) >= 3


def test_wordcloud_html_inlines_assets_and_escapes_data():
    html = build_wordcloud_html([("阅读", 5), ("</script><b>x</b>", 2)], theme="DARK")
    assert "echarts.init" in html
    assert "wordCloud" in html
    assert html.count("<script>") == 3
    assert REMOTE_SCRIPT_RE.search(html) is None
    assert "</script><b>x</b>" not in html
    assert "<\\/script>" in html


def test_wordcloud_html_empty_words_returns_message():
    html = build_wordcloud_html([])
    assert "暂无可展示" in html
    assert "echarts.init" not in html


def test_build_timeline_and_inline_html_use_segments_and_local_assets():
    timeline = build_timeline(WORDS, theme="MACARONS")
    html = build_timeline_html(timeline, theme="MACARONS")
    assert "baseOption" in html
    assert "options" in html
    assert "echarts.init" in html
    assert REMOTE_SCRIPT_RE.search(html) is None

    dumped = timeline.dump_options()
    option_text = dumped if isinstance(dumped, str) else json.dumps(dumped)
    option = json.loads(option_text)
    assert {"baseOption", "options"} <= set(option)
    assert "timeline" in option["baseOption"]
    assert "segmentStyle" not in option_text
    assert "toolbox" in option_text
    assert "saveAsImage" in option_text

    placeholder = build_timeline({}, theme="LIGHT")
    assert "baseOption" in build_timeline_html(placeholder, theme="LIGHT")


def test_export_timeline_html_replaces_remote_echarts_script(tmp_path):
    timeline = build_timeline(WORDS, theme="LIGHT")
    output = export_timeline_html(timeline, tmp_path / "timeline.html", theme="LIGHT")
    text = output.read_text(encoding="utf-8")
    assert output.exists()
    assert "baseOption" in text
    assert "echarts.init" in text
    assert REMOTE_SCRIPT_RE.search(text) is None
    assert "echarts-wordcloud" not in text


def test_export_timeline_html_escapes_payload_word_in_option_json(tmp_path):
    timeline = build_timeline({"开篇": [("</script><b>x</b>", 2)]}, theme="LIGHT")
    output = export_timeline_html(timeline, tmp_path / "payload.html", theme="LIGHT")
    text = output.read_text(encoding="utf-8")
    assert "</script><b>x</b>" not in text
    assert "<\\/script>" in text
    assert REMOTE_SCRIPT_RE.search(text) is None
    assert text.count("</script>") == 2
