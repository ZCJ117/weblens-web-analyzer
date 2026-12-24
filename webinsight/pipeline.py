"""End-to-end orchestration for URL and offline HTML analysis."""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

from .cleaner import clean_text, has_meaningful_text
from .errors import EmptyContentError, WebLensError
from .fetcher import decode_html, fetch_html
from .metrics import build_metrics
from .models import AnalysisOptions, AnalysisResult, FetchResult
from .parser import parse_html

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[1]
SAMPLES_DIR = REPO_ROOT / "data" / "samples"
DEFAULT_EXAMPLE_URL = "https://docs.python.org/zh-cn/3/tutorial/introduction.html"


def list_samples(samples_dir: Path | None = None) -> list[dict[str, str]]:
    base = Path(samples_dir) if samples_dir is not None else SAMPLES_DIR
    config_path = base / "sources.json"
    if not config_path.exists():
        return []
    try:
        entries = json.loads(config_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        logger.exception("Failed to read sample config: %s", config_path)
        return []
    return [dict(entry) for entry in entries if (base / entry["file"]).exists()]


def analyze_html(
    raw_bytes: bytes,
    *,
    source_name: str,
    base_url: str,
    options: AnalysisOptions,
    source_mode: str = "sample",
    fetch_result: FetchResult | None = None,
) -> AnalysisResult:
    started = time.perf_counter()
    headers = fetch_result.headers if fetch_result is not None else {}
    html_text, encoding, encoding_source = decode_html(raw_bytes, headers)
    if fetch_result is not None:
        fetch_result.encoding = encoding
        fetch_result.encoding_source = encoding_source

    document = parse_html(html_text, base_url)
    if not has_meaningful_text(document.main_text):
        raise EmptyContentError(
            "未提取到可用正文",
            "页面可能依赖 JavaScript 渲染或不是文章型页面，请更换公开网页或使用内置离线样例",
        )
    clean_result = clean_text(document.main_text, options)
    bundle = build_metrics(document, clean_result, base_url, options)
    document.paragraphs = bundle.paragraph_models

    warnings: list[str] = []
    if not document.links:
        warnings.append("未在该页面发现可用链接。")
    if not document.images:
        warnings.append("未在该页面发现可用图片。")
    if not clean_result.tokens_valid:
        warnings.append("清洗过滤后没有有效词，可尝试降低最小词长或减少自定义停用词。")
    if len(document.paragraphs) < 3:
        warnings.append("正文段落较少，部分统计图会自动跳过。")

    analyzed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return AnalysisResult(
        source_mode=source_mode,
        source_name=source_name,
        options=options,
        fetch=fetch_result,
        document=document,
        raw_bytes=raw_bytes,
        clean_text=clean_result.clean_text,
        encoding=encoding,
        encoding_source=encoding_source,
        stats=bundle.stats,
        word_freq=bundle.word_freq,
        waterfall=clean_result.waterfall,
        paragraphs=bundle.paragraphs,
        domains=bundle.domains,
        links=bundle.links,
        images=bundle.images,
        timeline_words=bundle.timeline_words,
        warnings=warnings,
        analyzed_at=analyzed_at,
        elapsed_ms=int((time.perf_counter() - started) * 1000),
    )


def analyze_url(url: str, options: AnalysisOptions) -> AnalysisResult:
    started = time.perf_counter()
    try:
        fetched = fetch_html(url)
        result = analyze_html(
            fetched.raw_bytes,
            source_name=fetched.final_url,
            base_url=fetched.final_url,
            options=options,
            source_mode="url",
            fetch_result=fetched,
        )
    except WebLensError:
        raise
    except Exception as exc:
        logger.exception("Unexpected error while analyzing URL")
        raise WebLensError("分析网页时发生意外错误", "请稍后重试，或改用内置离线样例") from exc
    result.elapsed_ms = int((time.perf_counter() - started) * 1000)
    return result


def analyze_sample(
    sample_id: str,
    options: AnalysisOptions,
    samples_dir: Path | None = None,
) -> AnalysisResult:
    base = Path(samples_dir) if samples_dir is not None else SAMPLES_DIR
    samples = list_samples(base)
    entry = next((sample for sample in samples if sample["id"] == sample_id), None)
    if entry is None:
        raise WebLensError("未找到指定的离线样例", "请选择一个存在的内置样例")
    raw_bytes = (base / entry["file"]).read_bytes()
    return analyze_html(
        raw_bytes,
        source_name=entry["label"],
        base_url=entry["base_url"],
        options=options,
        source_mode="sample",
    )
