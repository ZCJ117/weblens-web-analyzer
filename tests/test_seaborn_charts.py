import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pytest

from webinsight.charts.seaborn_charts import (
    build_histogram,
    build_pairplot,
    build_regression,
    sample_evenly,
)


def _frame(count: int = 12) -> pd.DataFrame:
    rows = []
    for i in range(count):
        chars = 20 + i * 24
        sentences = 1 + i % 4
        bucket = "短段" if chars < 80 else ("中段" if chars <= 200 else "长段")
        rows.append(
            {
                "字符数": chars,
                "句子数": sentences,
                "平均句长": round(chars / sentences, 2),
                "有效词数": round(chars * 0.55, 2),
                "长度分组": bucket,
            }
        )
    return pd.DataFrame(rows)


def test_histogram_returns_figure_and_empty_returns_none():
    fig = build_histogram(_frame())
    assert fig is not None
    plt.close(fig)
    assert build_histogram(pd.DataFrame(columns=["字符数"])) is None


def test_regression_returns_figure_and_correlation():
    result = build_regression(_frame())
    assert result is not None
    fig, corr = result
    assert -1.0 <= corr <= 1.0
    assert corr > 0.99
    plt.close(fig)


def test_regression_skips_small_or_constant_data():
    assert build_regression(_frame(2)) is None
    constant = _frame(5)
    constant["有效词数"] = 1.0
    assert build_regression(constant) is None


def test_regression_uses_even_sampling_for_large_input():
    frame = _frame(100)
    frame.loc[frame.index[1::2], "有效词数"] = 0.0
    sampled = sample_evenly(frame, 60)
    expected = sampled["字符数"].corr(sampled["有效词数"])
    result = build_regression(frame)
    assert result is not None
    fig, corr = result
    assert corr == pytest.approx(float(expected), abs=1e-9)
    plt.close(fig)


def test_sample_evenly_keeps_endpoints_and_limit():
    frame = _frame(100)
    sampled = sample_evenly(frame, 60)
    assert len(sampled) == 60
    assert sampled.iloc[0]["字符数"] == frame.iloc[0]["字符数"]
    assert sampled.iloc[-1]["字符数"] == frame.iloc[-1]["字符数"]
    assert sample_evenly(_frame(5), 60).shape[0] == 5


def test_pairplot_returns_figure_and_handles_small_or_single_group():
    fig = build_pairplot(_frame(12))
    assert fig is not None
    plt.close(fig)

    single_group = _frame(4)
    single_group["长度分组"] = "短段"
    fig2 = build_pairplot(single_group)
    assert fig2 is not None
    plt.close(fig2)

    assert build_pairplot(_frame(2)) is None
