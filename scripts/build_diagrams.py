"""Generate architecture and data-flow diagrams used in the report and slides."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from webinsight.charts.seaborn_charts import setup_chinese_font

OUT_DIR = ROOT / "docs" / "diagrams"
INK = "#14213D"
MUTED = "#64748B"
LINE = "#CBD5E1"
TEAL = "#0F766E"
TEAL_BG = "#E6F4F0"
AMBER = "#D97706"
AMBER_BG = "#FFF7ED"
PAPER = "#FAF8F3"


def _box(ax, x, y, w, h, title, subtitle="", face="#FFFFFF", edge=LINE, title_size=11, sub_size=8):
    ax.add_patch(
        FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.015,rounding_size=0.08",
            facecolor=face,
            edgecolor=edge,
            linewidth=1.4,
        )
    )
    if subtitle:
        ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=title_size, fontweight="bold", color=INK)
        ax.text(x + w / 2, y + h * 0.30, subtitle, ha="center", va="center", fontsize=sub_size, color=MUTED)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=title_size, fontweight="bold", color=INK)


def _arrow(ax, start, end, color=TEAL, rad=0.0, lw=1.8, ls="-"):
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=13,
            linewidth=lw,
            color=color,
            linestyle=ls,
            connectionstyle=f"arc3,rad={rad}",
        )
    )


def _canvas(w=13.2, h=6.6):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    fig.patch.set_facecolor(PAPER)
    ax.set_facecolor(PAPER)
    ax.set_xlim(0, 13.2)
    ax.set_ylim(0, 6.6)
    ax.axis("off")
    return fig, ax


def build_architecture():
    fig, ax = _canvas()
    ax.text(0.25, 6.25, "WebLens 系统架构", fontsize=17, fontweight="bold", color=INK)
    ax.text(0.25, 5.92, "展示层 / 核心管线 / 输出与部署", fontsize=9.5, color=MUTED)

    _box(
        ax, 0.25, 4.55, 9.35, 1.05,
        "展示层 · Streamlit UI（app.py + webinsight/ui）",
        "侧边栏输入与参数 · 6 个标签页：总览 / 词频 / 篇章 / 链接图片 / 动态图表 / 导出 · 样式与 HTML 转义",
        face="#FFFFFF", edge=TEAL, title_size=12,
    )
    _box(
        ax, 9.9, 4.55, 3.05, 1.05,
        "云端部署",
        "GitHub 公开仓库 →\nStreamlit Community Cloud（main / app.py）",
        face=AMBER_BG, edge=AMBER, title_size=11, sub_size=7.5,
    )
    _arrow(ax, (9.6, 5.07), (9.9, 5.07), color=AMBER, ls="--")
    ax.text(9.75, 5.22, "push", fontsize=7.5, color=AMBER, ha="center")

    ax.add_patch(
        FancyBboxPatch(
            (0.25, 2.35), 9.35, 1.85,
            boxstyle="round,pad=0.015,rounding_size=0.1",
            facecolor="#FFFFFF", edgecolor=LINE, linewidth=1.2, linestyle="--",
        )
    )
    ax.text(0.45, 3.97, "核心处理管线 · webinsight/pipeline.py（分析选项 AnalysisOptions）", fontsize=9.5, color=MUTED)
    xs = [0.45, 2.3, 4.15, 6.0, 7.85]
    labels = [
        ("URL 安全校验", "url_safety.py\n协议 / 端口 / DNS / 重定向"),
        ("抓取与解码", "fetcher.py\nrequests 流式 GET / 编码识别"),
        ("页面解析", "parser.py\nBeautifulSoup 正文与段落"),
        ("清洗与分词", "cleaner.py\n正则 / 停用词 / jieba"),
        ("指标与时间线", "metrics.py\nKPI / 段落 / 域名 / 三段词频"),
    ]
    for x, (title, sub) in zip(xs, labels):
        _box(ax, x, 2.58, 1.65, 1.2, title, sub, face=TEAL_BG, edge="#99D5CB", title_size=9.5, sub_size=7)
    for i in range(4):
        _arrow(ax, (xs[i] + 1.65, 3.18), (xs[i + 1], 3.18))

    _arrow(ax, (4.9, 4.55), (4.9, 4.2), lw=2)
    ax.text(5.02, 4.36, "调用 analyze_url() / analyze_sample()", fontsize=8, color=TEAL)

    _box(
        ax, 0.25, 0.35, 3.05, 1.25,
        "可视化引擎 · webinsight/charts",
        "echarts_options（瀑布 / 柱 / 线 / 饼）\nseaborn_charts（直方 / 回归 / pairplot）\npyecharts_charts（Timeline / 词云 HTML）",
        face="#FFFFFF", edge=TEAL, title_size=10, sub_size=7.6,
    )
    _box(
        ax, 3.55, 0.35, 2.85, 1.25,
        "导出与存储 · storage.py",
        "UTF-8 BOM CSV / JSON / TXT / 原始 HTML\nsave_run_dir() 本地运行目录",
        face="#FFFFFF", edge=TEAL, title_size=10, sub_size=7.2,
    )
    _box(
        ax, 6.65, 0.35, 2.95, 1.25,
        "命令行入口 · cli.py",
        "python -m webinsight.cli <url>\n或 --sample article_zh / gbk_page",
        face="#FFFFFF", edge=TEAL, title_size=10, sub_size=7.8,
    )
    _arrow(ax, (3.0, 2.35), (2.0, 1.6))
    ax.text(2.3, 1.95, "AnalysisResult", fontsize=7.5, color=TEAL)
    _arrow(ax, (5.4, 2.35), (5.0, 1.6))
    _arrow(ax, (8.0, 2.35), (8.3, 1.6), ls="--")

    ax.text(0.25, 0.12, "图 1  WebLens 分层架构：安全、抓取、解析、清洗、指标、可视化与导出", fontsize=8.5, color=MUTED)
    fig.savefig(OUT_DIR / "architecture.png", bbox_inches="tight", facecolor=PAPER)
    plt.close(fig)


def build_data_flow():
    fig, ax = _canvas(13.2, 5.6)
    ax.text(0.25, 5.25, "WebLens 端到端数据流", fontsize=17, fontweight="bold", color=INK)
    ax.text(0.25, 4.92, "从用户输入到可视化与导出的 8 个处理阶段", fontsize=9.5, color=MUTED)
    steps_row1 = [
        ("1 输入", "公开 URL 或离线样例\nTop N / 最小词长 / 停用词 / 主题"),
        ("2 URL 安全校验", "语法、端口、凭据\nDNS 全地址拦截内网"),
        ("3 请求与重定向", "流式 GET、超时与重试\n逐跳校验，最多 3 跳"),
        ("4 编码识别与解码", "响应头 → BOM → meta\n→ chardet → 兜底"),
    ]
    steps_row2 = [
        ("5 解析抽取", "标题 / 描述 / 正文\n段落 / 链接 / 图片"),
        ("6 清洗与分词", "实体 / 标点 / 空白\n停用词与 jieba + Counter"),
        ("7 指标与切片", "KPI / 段落指标 / 域名\n开篇·中段·结尾词频"),
        ("8 可视化与导出", "4 类图表引擎\nCSV / JSON / HTML 下载"),
    ]
    w, h, gap = 2.85, 1.25, 0.28
    y1, y2 = 3.05, 0.75
    xs = [0.25 + i * (w + gap) for i in range(4)]
    for x, (title, sub) in zip(xs, steps_row1):
        _box(ax, x, y1, w, h, title, sub, face=TEAL_BG, edge="#99D5CB", title_size=10.5, sub_size=7.5)
    for x, (title, sub) in zip(xs, steps_row2):
        _box(ax, x, y2, w, h, title, sub, face=AMBER_BG, edge="#F5C78B", title_size=10.5, sub_size=7.5)
    for i in range(3):
        _arrow(ax, (xs[i] + w, y1 + h / 2), (xs[i + 1], y1 + h / 2))
        _arrow(ax, (xs[i] + w, y2 + h / 2), (xs[i + 1], y2 + h / 2))
    _arrow(ax, (xs[3] + w / 2, y1), (xs[3] + w / 2, y2 + h), lw=2)
    ax.text(
        xs[3] + w / 2 + 0.12, (y1 + y2 + h) / 2,
        "AnalysisResult 中间数据\n与图表/导出组装", fontsize=7.6, color=TEAL, va="center",
    )
    ax.text(0.25, 0.25, "图 2  WebLens 数据流：每一步均以纯文本/DataFrame/模型对象传递，不执行抓取页面中的脚本", fontsize=8.5, color=MUTED)
    fig.savefig(OUT_DIR / "data_flow.png", bbox_inches="tight", facecolor=PAPER)
    plt.close(fig)


def main() -> None:
    setup_chinese_font()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_architecture()
    build_data_flow()
    print(f"diagrams written to {OUT_DIR}")


if __name__ == "__main__":
    main()
