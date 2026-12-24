"""Seaborn figures with Chinese font fallback for Streamlit Cloud."""
from __future__ import annotations

from functools import lru_cache

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib import font_manager

FONT_CANDIDATES = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei"]
PAIR_VARS = ["字符数", "句子数", "平均句长", "有效词数"]
TEAL = "#0F766E"
AMBER = "#D97706"
INK = "#1F2937"
MUTED = "#475569"


@lru_cache(maxsize=1)
def setup_chinese_font() -> str | None:
    plt.rcParams["axes.unicode_minus"] = False
    available = {font.name for font in font_manager.fontManager.ttflist}
    for candidate in FONT_CANDIDATES:
        if candidate in available:
            plt.rcParams["font.sans-serif"] = [candidate, "DejaVu Sans"]
            return candidate
    return None


def _t(chinese: str, english: str) -> str:
    return chinese if setup_chinese_font() else english


def sample_evenly(df: pd.DataFrame, max_n: int) -> pd.DataFrame:
    if len(df) <= max_n:
        return df.copy()
    if max_n <= 1:
        return df.iloc[[0]].copy()
    indices = [round(i * (len(df) - 1) / (max_n - 1)) for i in range(max_n)]
    return df.iloc[indices].drop_duplicates().reset_index(drop=True)


def build_histogram(paragraph_df: pd.DataFrame):
    if paragraph_df is None or paragraph_df.empty:
        return None
    values = pd.to_numeric(paragraph_df["字符数"], errors="coerce").dropna()
    if values.empty:
        return None
    setup_chinese_font()
    fig, ax = plt.subplots(figsize=(7.4, 3.8), dpi=110)
    bins = min(20, max(5, len(values) // 2))
    sns.histplot(
        x=values,
        kde=len(values) >= 3 and values.nunique() > 1,
        bins=bins,
        color=TEAL,
        edgecolor="white",
        alpha=0.85,
        ax=ax,
    )
    ax.set_title(_t("段落长度分布", "Paragraph Length Distribution"), loc="left", fontsize=12, fontweight="bold", color=INK)
    ax.set_xlabel(_t("段落字符数", "Characters"), color=MUTED)
    ax.set_ylabel(_t("段落数量", "Count"), color=MUTED)
    sns.despine(ax=ax)
    fig.tight_layout()
    return fig


def build_regression(paragraph_df: pd.DataFrame, max_n: int = 60):
    if paragraph_df is None or len(paragraph_df) < 3:
        return None
    sampled = sample_evenly(paragraph_df, max_n)
    valid = pd.DataFrame(
        {
            "字符数": pd.to_numeric(sampled["字符数"], errors="coerce"),
            "有效词数": pd.to_numeric(sampled["有效词数"], errors="coerce"),
        }
    ).dropna()
    if len(valid) < 3 or valid["字符数"].nunique() < 2 or valid["有效词数"].nunique() < 2:
        return None
    corr = valid["字符数"].corr(valid["有效词数"])
    if pd.isna(corr):
        return None
    setup_chinese_font()
    fig, ax = plt.subplots(figsize=(7.4, 3.9), dpi=110)
    sns.regplot(
        data=valid,
        x="字符数",
        y="有效词数",
        ax=ax,
        ci=None,
        scatter_kws={"s": 28, "alpha": 0.6, "color": TEAL, "edgecolor": "white", "linewidths": 0.6},
        line_kws={"color": AMBER, "linewidth": 2},
    )
    title = _t(f"段落长度与有效词数回归（r = {corr:.3f}）", f"Length vs Words (r = {corr:.3f})")
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK)
    ax.set_xlabel(_t("段落字符数", "Characters"), color=MUTED)
    ax.set_ylabel(_t("有效词数", "Words"), color=MUTED)
    sns.despine(ax=ax)
    fig.tight_layout()
    return fig, float(corr)


def build_pairplot(paragraph_df: pd.DataFrame, max_n: int = 60):
    if paragraph_df is None or len(paragraph_df) < 3:
        return None
    data = sample_evenly(paragraph_df, max_n).copy()
    for column in PAIR_VARS:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data = data.dropna(subset=PAIR_VARS)
    if len(data) < 3 or data["字符数"].nunique() < 2:
        return None
    setup_chinese_font()
    use_hue = data["长度分组"].nunique() > 1
    grid = sns.pairplot(
        data,
        vars=PAIR_VARS,
        hue="长度分组" if use_hue else None,
        diag_kind="hist",
        height=1.85,
        plot_kws={"s": 18, "alpha": 0.65, "edgecolor": "white", "linewidth": 0.4},
        diag_kws={"bins": 8, "alpha": 0.75},
    )
    grid.fig.suptitle(
        _t("段落指标成对关系", "Paragraph Metric Relationships"),
        x=0.02,
        ha="left",
        y=1.015,
        fontsize=13,
        fontweight="bold",
        color=INK,
    )
    return grid.fig
