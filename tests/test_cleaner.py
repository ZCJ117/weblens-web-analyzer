from webinsight.cleaner import (
    build_clean_text,
    clean_text,
    count_effective_words,
    has_meaningful_text,
    load_stopwords,
)
from webinsight.models import AnalysisOptions


def test_build_clean_text_removes_noise_and_lowercases():
    raw = "Hello,  World! 访问 https://example.com 或 mail@test.com，版本 2024 年。"
    assert build_clean_text(raw) == "hello world 访问 或 版本 2024 年"


def test_build_clean_text_stops_url_before_cjk_prose():
    raw = "访问https://example.com。本文介绍Python"
    assert build_clean_text(raw) == "访问 本文介绍python"


def test_default_stopwords_file_contains_common_words():
    stopwords = load_stopwords()
    assert "的" in stopwords
    assert "the" in stopwords
    assert "和" in stopwords


def test_has_meaningful_text():
    assert has_meaningful_text("这里有一段中文") is True
    assert has_meaningful_text("abc") is True
    assert has_meaningful_text("12345") is True
    assert has_meaningful_text("，。！？ ——") is False
    assert has_meaningful_text("   ") is False


def test_clean_text_filters_in_order_and_waterfall_is_conserved():
    options = AnalysisOptions(min_word_len=2, remove_stopwords=True, custom_stopwords=frozenset({"数据"}))
    result = clean_text(
        "数据 分析 的 the a 123 ， 分析 平台 数据",
        options,
        stopwords=frozenset({"的", "the"}),
    )
    assert result.tokens_valid == ["分析", "分析", "平台"]
    assert result.word_freq["分析"] == 2
    assert result.word_freq["平台"] == 1

    stages = result.waterfall
    assert [stage.name for stage in stages] == [
        "原始词元", "去内置停用词", "去自定义停用词", "过短词与纯数字", "最终有效词",
    ]
    assert [stage.delta for stage in stages] == [0, -2, -2, -2, 0]
    assert [stage.remaining for stage in stages] == [9, 7, 5, 3, 3]
    assert len(result.tokens_before) == stages[-1].remaining - sum(s.delta for s in stages[1:-1])


def test_clean_text_without_builtin_stopword_filter_still_applies_custom_and_length():
    options = AnalysisOptions(min_word_len=2, remove_stopwords=False, custom_stopwords=frozenset({"数据"}))
    result = clean_text(
        "数据 分析 的 the a 123 ， 分析 平台 数据",
        options,
        stopwords=frozenset({"的", "the"}),
    )
    assert result.tokens_valid == ["分析", "the", "分析", "平台"]
    assert [stage.delta for stage in result.waterfall] == [0, 0, -2, -3, 0]
    assert result.waterfall[-1].remaining == 4


def test_clean_text_handles_empty_and_numeric_only_text():
    options = AnalysisOptions()
    empty = clean_text("", options, stopwords=frozenset())
    assert empty.tokens_valid == []
    assert empty.word_freq == {}
    numeric = clean_text("123 456", options, stopwords=frozenset())
    assert numeric.clean_text == "123 456"
    assert numeric.tokens_valid == []


def test_clean_text_default_stopwords_are_applied_unless_explicitly_passed():
    options = AnalysisOptions(min_word_len=1, remove_stopwords=True, custom_stopwords=frozenset())
    result = clean_text("的 the", options)
    assert result.tokens_valid == []


def test_count_effective_words_matches_filtered_count():
    options = AnalysisOptions(min_word_len=2, remove_stopwords=True, custom_stopwords=frozenset())
    assert count_effective_words("数据 分析 的 平台", options, stopwords=frozenset({"的"})) == 3
