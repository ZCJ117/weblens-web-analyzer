import json

import pytest

from webinsight import pipeline
from webinsight.errors import EmptyContentError, FetchError, WebLensError
from webinsight.models import AnalysisOptions, FetchResult
from webinsight.pipeline import (
    DEFAULT_EXAMPLE_URL,
    analyze_html,
    analyze_sample,
    analyze_url,
    list_samples,
)


def test_list_samples_includes_bundled_samples():
    ids = [sample["id"] for sample in list_samples()]
    assert "article_zh" in ids
    assert "gbk_page" in ids


def test_analyze_bundled_article_end_to_end():
    options = AnalysisOptions(top_n=10, min_word_len=2)
    result = analyze_sample("article_zh", options)
    assert result.source_mode == "sample"
    assert result.source_name == "中文文章示例"
    assert result.fetch is None
    assert "城市公园" in result.document.title
    assert result.encoding.lower() in {"utf-8", "utf-8-sig"}
    assert result.stats["char_count"] > 200
    assert result.stats["paragraph_count"] >= 5
    assert not result.word_freq.empty
    assert list(result.timeline_words.keys()) == ["开篇", "中段", "结尾"]
    assert not result.links.empty
    assert not result.images.empty
    assert result.clean_text
    assert result.elapsed_ms >= 0
    assert result.options == options


def test_analyze_bundled_gbk_sample_decodes_without_replacement_char():
    result = analyze_sample("gbk_page", AnalysisOptions())
    assert "gb" in result.encoding.lower()
    assert "�" not in result.document.main_text
    assert "图书馆" in result.document.title
    assert result.encoding_source == "HTML meta"


def test_analyze_sample_unknown_raises_web_lens_error():
    with pytest.raises(WebLensError) as exc_info:
        analyze_sample("missing_sample", AnalysisOptions())
    assert "未找到" in exc_info.value.message


def test_analyze_html_empty_content_raises():
    raw = "<html><body><nav>只有导航</nav><script>var a = 1;</script></body></html>".encode("utf-8")
    with pytest.raises(EmptyContentError):
        analyze_html(raw, source_name="empty", base_url="https://example.com/", options=AnalysisOptions())


def test_analyze_url_uses_fetch_result(monkeypatch):
    html = """<html><head><title>在线页面</title><meta charset="utf-8"></head><body><article>
    <h1>在线页面</h1><p>这是一段足够长的在线页面正文，用于测试在线分析流程。</p>
    <p>第二段正文同样足够长，包含关键词阅读和城市公共空间。</p>
    <p>第三段正文继续补充内容，确保段落统计与词频都有结果。</p>
    </article></body></html>""".encode("utf-8")
    fetched = FetchResult(
        final_url="https://example.com/article",
        status_code=200,
        headers={"content-type": "text/html; charset=utf-8"},
        raw_bytes=html,
        encoding="utf-8",
        encoding_source="响应头",
        elapsed_ms=12,
    )
    monkeypatch.setattr(pipeline, "fetch_html", lambda url: fetched)
    result = analyze_url("https://example.com/article", AnalysisOptions())
    assert result.source_mode == "url"
    assert result.source_name == "https://example.com/article"
    assert result.fetch is fetched
    assert result.document.title == "在线页面"
    assert result.elapsed_ms >= 0


def test_analyze_url_propagates_fetch_error(monkeypatch):
    def fail(_url):
        raise FetchError("目标网站拒绝访问（HTTP 403）", "请更换公开网页")

    monkeypatch.setattr(pipeline, "fetch_html", fail)
    with pytest.raises(FetchError) as exc_info:
        analyze_url("https://example.com/blocked", AnalysisOptions())
    assert "403" in exc_info.value.message


def test_analyze_url_wraps_unexpected_exception(monkeypatch):
    def boom(_url):
        raise RuntimeError("unexpected")

    monkeypatch.setattr(pipeline, "fetch_html", boom)
    with pytest.raises(WebLensError) as exc_info:
        analyze_url("https://example.com/boom", AnalysisOptions())
    assert "意外错误" in exc_info.value.message


@pytest.mark.live
def test_default_example_url_live():
    result = analyze_url(DEFAULT_EXAMPLE_URL, AnalysisOptions())
    assert result.stats["char_count"] > 0
    assert result.document.title
