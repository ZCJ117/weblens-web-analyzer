from webinsight.ui.styles import (
    error_card_html,
    info_rows_html,
    landing_html,
    metric_cards_html,
    result_header_html,
)


def test_metric_cards_format_numbers():
    html = metric_cards_html(
        {
            "char_count": 1234,
            "valid_word_count": 56,
            "paragraph_count": 7,
            "link_count": 3,
            "image_count": 2,
            "reading_minutes": 4,
        }
    )
    assert "正文字符" in html
    assert "1,234" in html
    assert "56" in html
    assert "4 分钟" in html
    assert html.count('class="wl-metric"') == 6


def test_dynamic_text_is_escaped():
    header = result_header_html(
        title="<script>alert(1)</script>",
        source_label="来源 & 测试",
        meta='"quoted" <b>bold</b>',
    )
    assert "<script>" not in header
    assert "&lt;script&gt;" in header
    assert "来源 &amp; 测试" in header
    assert "&lt;b&gt;" in header

    rows = info_rows_html([("标题", "<img src=x onerror=alert(1)>"), ("描述", "a & b")])
    assert "<img" not in rows
    assert "&lt;img" in rows
    assert "a &amp; b" in rows

    error = error_card_html("<b>错误</b>", "<script>fix()</script>")
    assert "<b>错误</b>" not in error
    assert "&lt;b&gt;错误&lt;/b&gt;" in error
    assert "<script>fix()</script>" not in error


def test_landing_html_contains_brand_and_three_features():
    html = landing_html()
    assert "WebLens" in html
    assert "把一页网页，读成一张图" in html
    assert html.count('class="wl-feature"') == 3
