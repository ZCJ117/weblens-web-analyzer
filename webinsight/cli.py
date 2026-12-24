"""Command-line interface: python -m webinsight.cli <url> | --sample <id>."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .charts.pyecharts_charts import THEME_STYLES, build_timeline, export_timeline_html
from .errors import WebLensError
from .models import AnalysisOptions
from .pipeline import analyze_sample, analyze_url
from .storage import save_run_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m webinsight.cli",
        description="WebLens 命令行网页分析工具：输出原始 HTML、清洗文本、CSV、JSON 与独立动态图表。",
    )
    parser.add_argument("url", nargs="?", help="公开网页 URL；与 --sample 二选一")
    parser.add_argument("--sample", metavar="ID", help="内置离线样例 ID，例如 article_zh 或 gbk_page")
    parser.add_argument("--top-n", type=int, default=15, choices=range(10, 31), metavar="10-30", help="高频词数量（默认 15）")
    parser.add_argument("--min-word-len", type=int, default=2, choices=(1, 2, 3), help="最小词长（默认 2）")
    parser.add_argument("--no-stopwords", action="store_true", help="不过滤内置停用词")
    parser.add_argument("--theme", choices=tuple(THEME_STYLES.keys()), default="LIGHT", help="动态图表主题")
    parser.add_argument("--out", type=Path, default=Path("data/runs"), help="输出根目录")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if bool(args.url) == bool(args.sample):
        parser.error("请提供 URL，或使用 --sample 指定离线样例（二选一）")

    options = AnalysisOptions(
        top_n=args.top_n,
        min_word_len=args.min_word_len,
        remove_stopwords=not args.no_stopwords,
        theme=args.theme,
    )
    try:
        if args.sample:
            result = analyze_sample(args.sample, options)
        else:
            result = analyze_url(args.url, options)
        folder = save_run_dir(result, args.out)
        timeline = build_timeline(result.timeline_words, theme=args.theme)
        export_timeline_html(timeline, folder / "pyecharts_timeline.html", theme=args.theme)
    except WebLensError as exc:
        print(f"分析失败：{exc.message}", file=sys.stderr)
        if exc.suggestion:
            print(f"建议：{exc.suggestion}", file=sys.stderr)
        return 1

    print(f"分析完成：{result.document.title}")
    print(f"输出目录：{folder}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
