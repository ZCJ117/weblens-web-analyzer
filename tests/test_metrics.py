from webinsight.cleaner import clean_text
from webinsight.metrics import build_metrics
from webinsight.models import AnalysisOptions, ImageItem, LinkItem, PageDocument, Paragraph


def _paragraph(index, text, kind="paragraph"):
    return Paragraph(index=index, kind=kind, text=text)


def _document(paragraphs, links=None, images=None):
    return PageDocument(
        title="测试文档",
        description="",
        lang="zh-CN",
        main_text="\n".join(p.text for p in paragraphs),
        paragraphs=paragraphs,
        links=links or [],
        images=images or [],
    )


def test_build_metrics_summary_and_paragraph_table():
    paragraphs = [
        _paragraph(1, "短段落内容。"),
        _paragraph(2, "这是一个中等的段落，用来测试句子数量和长度分组，" * 4 + "仍然属于同一句话。这里有第二句话！"),
        _paragraph(3, "长" * 220 + "。"),
    ]
    options = AnalysisOptions(min_word_len=1, remove_stopwords=False, custom_stopwords=frozenset())
    doc = _document(paragraphs)
    clean = clean_text(doc.main_text, options, stopwords=frozenset())
    bundle = build_metrics(doc, clean, "https://example.com/", options)

    assert bundle.stats["paragraph_count"] == 3
    assert bundle.stats["char_count"] == sum(p.char_count for p in bundle.paragraph_models)
    assert bundle.stats["valid_word_count"] == len(clean.tokens_valid)
    assert bundle.stats["unique_word_count"] == len(clean.word_freq)
    assert bundle.stats["reading_minutes"] >= 1

    table = bundle.paragraphs
    assert list(table.columns) == ["序号", "类型", "长度分组", "字符数", "句子数", "平均句长", "有效词数", "标点数", "链接数", "文本"]
    assert list(table["长度分组"]) == ["短段", "中段", "长段"]
    second = bundle.paragraph_models[1]
    assert second.sentence_count == 2
    assert second.avg_sentence_len == round(second.char_count / 2, 2)
    assert second.effective_word_count > 0

    word_table = bundle.word_freq
    assert list(word_table.columns) == ["排名", "词语", "次数", "占比(%)"]
    assert word_table["次数"].is_monotonic_decreasing


def test_domains_are_grouped_top_six_plus_other():
    links = []
    domains = [f"d{i}.example.com" for i in range(1, 9)]
    for index in range(30):
        domain = domains[index % 8]
        links.append(LinkItem(url=f"https://{domain}/p{index}", anchor_text="link", domain=domain, is_internal=False))
    options = AnalysisOptions(min_word_len=1, remove_stopwords=False)
    doc = _document([_paragraph(1, "一段足够长的正文内容。")], links=links)
    clean = clean_text(doc.main_text, options, stopwords=frozenset())
    bundle = build_metrics(doc, clean, "https://example.com/", options)

    assert list(bundle.domains.columns) == ["域名", "数量", "占比(%)"]
    assert len(bundle.domains) == 7
    assert bundle.domains.iloc[-1]["域名"] == "其他"
    assert sum(bundle.domains["数量"]) == len(links)
    assert bundle.domains["数量"].iloc[:-1].is_monotonic_decreasing
    assert abs(bundle.domains["占比(%)"].sum() - 100.0) < 0.2
    assert bundle.links.iloc[0]["是否站内"] == "否"
    assert len(bundle.images) == 0


def test_domains_without_links_returns_empty_table_with_columns():
    options = AnalysisOptions(min_word_len=1, remove_stopwords=False)
    doc = _document([_paragraph(1, "一段足够长的正文内容。")])
    clean = clean_text(doc.main_text, options, stopwords=frozenset())
    bundle = build_metrics(doc, clean, "https://example.com/", options)
    assert bundle.domains.empty
    assert list(bundle.domains.columns) == ["域名", "数量", "占比(%)"]
    assert bundle.links.empty
    assert list(bundle.links.columns) == ["序号", "链接文本", "地址", "域名", "是否站内"]
    assert bundle.images.empty
    assert list(bundle.images.columns) == ["序号", "alt 文本", "图片地址", "域名"]


def test_timeline_words_split_three_segments_and_single_segment_fallback():
    paragraphs = [
        _paragraph(1, "苹果 香蕉 城市 阅读。"),
        _paragraph(2, "阅读 阅读 城市 公园。"),
        _paragraph(3, "公园 苹果 苹果 阅读。"),
        _paragraph(4, "社区 社区 阅读 活动。"),
        _paragraph(5, "活动 活动 社区 公园。"),
    ]
    options = AnalysisOptions(min_word_len=2, remove_stopwords=False, custom_stopwords=frozenset())
    doc = _document(paragraphs)
    clean = clean_text(doc.main_text, options, stopwords=frozenset())
    bundle = build_metrics(doc, clean, "https://example.com/", options)
    assert list(bundle.timeline_words.keys()) == ["开篇", "中段", "结尾"]
    for items in bundle.timeline_words.values():
        assert len(items) <= 10
        assert [count for _, count in items] == sorted((count for _, count in items), reverse=True)

    doc2 = _document(paragraphs[:2])
    clean2 = clean_text(doc2.main_text, options, stopwords=frozenset())
    bundle2 = build_metrics(doc2, clean2, "https://example.com/", options)
    assert list(bundle2.timeline_words.keys()) == ["全文"]


def test_build_metrics_handles_zero_valid_tokens():
    options = AnalysisOptions(min_word_len=3, remove_stopwords=True, custom_stopwords=frozenset({"测试"}))
    doc = _document([_paragraph(1, "测试 的 the 啊")])
    clean = clean_text("测试 的 the 啊", options, stopwords=frozenset({"的", "the", "啊"}))
    bundle = build_metrics(doc, clean, "https://example.com/", options)
    assert clean.tokens_valid == []
    assert bundle.stats["valid_word_count"] == 0
    assert bundle.word_freq.empty
    assert list(bundle.word_freq.columns) == ["排名", "词语", "次数", "占比(%)"]
