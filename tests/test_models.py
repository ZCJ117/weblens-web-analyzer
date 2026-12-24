import pytest

from webinsight.errors import BlockedURLError, WebLensError
from webinsight.models import AnalysisOptions, Paragraph, WaterfallStage


def test_error_exposes_message_and_suggestion():
    err = BlockedURLError("不能访问内网", "请换公开网址")
    assert isinstance(err, WebLensError)
    assert err.message == "不能访问内网"
    assert err.suggestion == "请换公开网址"
    assert str(err) == "不能访问内网"


def test_options_defaults_and_custom_stopwords_are_normalized():
    opts = AnalysisOptions(custom_stopwords=frozenset({"  测试 ", "Test", ""}))
    assert opts.top_n == 15
    assert opts.min_word_len == 2
    assert opts.remove_stopwords is True
    assert opts.theme == "LIGHT"
    assert opts.custom_stopwords == frozenset({"测试", "test"})


@pytest.mark.parametrize("kwargs", [{"top_n": 9}, {"top_n": 31}, {"min_word_len": 0}, {"theme": "UNKNOWN"}])
def test_options_reject_invalid_values(kwargs):
    with pytest.raises(ValueError):
        AnalysisOptions(**kwargs)


def test_paragraph_has_zero_metric_defaults():
    p = Paragraph(index=1, kind="paragraph", text="测试文本内容足够长")
    assert p.char_count == 0
    assert p.sentence_count == 0
    assert p.length_bucket == "短段"


def test_waterfall_stage_stores_delta_and_remaining():
    stage = WaterfallStage(name="去内置停用词", delta=-10, remaining=90)
    assert stage.delta == -10
    assert stage.remaining == 90
