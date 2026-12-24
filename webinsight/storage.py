"""Serialize analysis results and write local run artifacts."""
from __future__ import annotations

import json
import re
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import pandas as pd

from .models import AnalysisResult


def sanitize_name(value: str, default: str = "page") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value or "").strip("._-")
    return (cleaned or default)[:50]


def _source_host(result: AnalysisResult) -> str:
    if result.fetch is not None:
        hostname = urlsplit(result.fetch.final_url).hostname or "page"
        return sanitize_name(hostname, default="page")
    return sanitize_name(result.source_name, default="sample")


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False, lineterminator="\n").encode("utf-8-sig")


def _records(df: pd.DataFrame) -> list[dict[str, Any]]:
    if df.empty:
        return []
    return json.loads(df.to_json(orient="records", force_ascii=False))


def result_to_dict(result: AnalysisResult) -> dict[str, Any]:
    options = asdict(result.options)
    options["custom_stopwords"] = sorted(options["custom_stopwords"])
    fetch_data = None
    if result.fetch is not None:
        fetch_data = {
            "final_url": result.fetch.final_url,
            "status_code": result.fetch.status_code,
            "headers": result.fetch.headers,
            "encoding": result.fetch.encoding,
            "encoding_source": result.fetch.encoding_source,
            "elapsed_ms": result.fetch.elapsed_ms,
        }
    return {
        "source_mode": result.source_mode,
        "source_name": result.source_name,
        "analyzed_at": result.analyzed_at,
        "elapsed_ms": result.elapsed_ms,
        "encoding": result.encoding,
        "encoding_source": result.encoding_source,
        "options": options,
        "fetch": fetch_data,
        "stats": result.stats,
        "warnings": result.warnings,
        "document": {
            "title": result.document.title,
            "description": result.document.description,
            "lang": result.document.lang,
            "headings": result.document.headings,
            "main_text": result.document.main_text,
        },
        "clean_text": result.clean_text,
        "word_freq": _records(result.word_freq),
        "waterfall": [asdict(stage) for stage in result.waterfall],
        "paragraphs": _records(result.paragraphs),
        "domains": _records(result.domains),
        "links": _records(result.links),
        "images": _records(result.images),
        "timeline_words": {
            label: [{"word": word, "count": count} for word, count in items]
            for label, items in result.timeline_words.items()
        },
    }


def analysis_json_bytes(result: AnalysisResult) -> bytes:
    return json.dumps(result_to_dict(result), ensure_ascii=False, indent=2).encode("utf-8")


def export_filename(result: AnalysisResult, kind: str, ext: str) -> str:
    return f"weblens_{_source_host(result)}_{kind}.{ext}"


def save_run_dir(result: AnalysisResult, output_root: Path) -> Path:
    root = Path(output_root)
    root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base_name = f"{stamp}_{_source_host(result)}"
    folder = root / base_name
    counter = 1
    while folder.exists():
        counter += 1
        folder = root / f"{base_name}_{counter}"
    folder.mkdir(parents=True)
    (folder / "raw.html").write_bytes(result.raw_bytes)
    (folder / "clean_text.txt").write_text(result.clean_text, encoding="utf-8")
    (folder / "analysis.json").write_bytes(analysis_json_bytes(result))
    (folder / "words.csv").write_bytes(dataframe_to_csv_bytes(result.word_freq))
    (folder / "paragraphs.csv").write_bytes(dataframe_to_csv_bytes(result.paragraphs))
    (folder / "links.csv").write_bytes(dataframe_to_csv_bytes(result.links))
    (folder / "images.csv").write_bytes(dataframe_to_csv_bytes(result.images))
    return folder
