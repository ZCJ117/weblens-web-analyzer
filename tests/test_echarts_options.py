import pandas as pd

from webinsight.charts.echarts_options import (
    PALETTE,
    domain_pie_option,
    line_option,
    waterfall_option,
    word_bar_option,
)
from webinsight.models import WaterfallStage


def test_waterfall_option_builds_placeholder_and_visible_bars():
    stages = [
        WaterfallStage("原始词元", 0, 100),
        WaterfallStage("去内置停用词", -20, 80),
        WaterfallStage("去自定义停用词", 0, 80),
        WaterfallStage("过短词与纯数字", -10, 70),
        WaterfallStage("最终有效词", 0, 70),
    ]
    option = waterfall_option(stages)
    assert option["tooltip"]["trigger"] == "axis"
    assert option["xAxis"]["data"] == [s.name for s in stages]
    placeholder, visible = option["series"]
    assert placeholder["data"] == [0, 80, 80, 70, 0]
    assert visible["data"][0]["value"] == 100
    assert visible["data"][0]["kind"] == "start"
    assert visible["data"][1]["value"] == 20
    assert visible["data"][1]["removed"] == 20
    assert visible["data"][1]["remaining"] == 80
    assert visible["data"][1]["kind"] == "drop"
    assert visible["data"][2]["value"] == 0
    assert visible["data"][4]["value"] == 70
    assert visible["data"][4]["kind"] == "end"


def test_word_bar_option_contains_totals_and_datazoom_only_when_long():
    option = word_bar_option([("阅读", 5), ("公园", 3)], total_tokens=10)
    assert option["yAxis"]["data"] == ["阅读", "公园"]
    assert option["yAxis"]["inverse"] is True
    assert option["tooltip"]["trigger"] == "axis"
    data = option["series"][0]["data"]
    assert data[0]["value"] == 5
    assert data[0]["total"] == 10
    assert "dataZoom" not in option

    long_option = word_bar_option([(f"词{i}", 30 - i) for i in range(25)], total_tokens=400)
    assert "dataZoom" in long_option


def test_line_option_has_two_series_and_axis_tooltip():
    frame = pd.DataFrame({"序号": [1, 2, 3], "字符数": [10, 20, 30], "有效词数": [4, 8, 12]})
    option = line_option(frame)
    assert option["tooltip"]["trigger"] == "axis"
    assert option["xAxis"]["data"] == ["1", "2", "3"]
    assert [series["name"] for series in option["series"]] == ["字符数", "有效词数"]
    assert option["series"][0]["data"] == [10, 20, 30]


def test_echarts_options_handle_empty_data_without_error():
    option = word_bar_option([], total_tokens=0)
    assert option["series"][0]["data"] == []
    line = line_option(pd.DataFrame(columns=["序号", "字符数", "有效词数"]))
    assert line["series"][0]["data"] == []
    pie = domain_pie_option(pd.DataFrame(columns=["域名", "数量", "占比(%)"]))
    assert pie["series"][0]["data"] == []


def test_domain_pie_option_maps_names_and_values():
    domains = pd.DataFrame({"域名": ["a.com", "b.com", "其他"], "数量": [7, 2, 1], "占比(%)": [70.0, 20.0, 10.0]})
    option = domain_pie_option(domains)
    assert option["tooltip"]["trigger"] == "item"
    assert option["series"][0]["type"] == "pie"
    assert option["series"][0]["data"] == [
        {"name": "a.com", "value": 7},
        {"name": "b.com", "value": 2},
        {"name": "其他", "value": 1},
    ]
    assert len(PALETTE) == 8
