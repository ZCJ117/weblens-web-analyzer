"""Dataclasses shared by the analysis pipeline, charts and UI."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

import pandas as pd


VALID_THEMES = ("LIGHT", "DARK", "MACARONS", "CHALK")


@dataclass(frozen=True)
class AnalysisOptions:
    top_n: int = 15
    min_word_len: int = 2
    remove_stopwords: bool = True
    custom_stopwords: frozenset[str] = frozenset()
    theme: str = "LIGHT"

    def __post_init__(self) -> None:
        if not 10 <= self.top_n <= 30:
            raise ValueError("top_n 必须在 10 到 30 之间")
        if not 1 <= self.min_word_len <= 3:
            raise ValueError("min_word_len 必须在 1 到 3 之间")
        if self.theme not in VALID_THEMES:
            raise ValueError(f"theme 必须是 {VALID_THEMES} 之一")
        normalized = frozenset(w.strip().lower() for w in self.custom_stopwords if w and w.strip())
        object.__setattr__(self, "custom_stopwords", normalized)


@dataclass
class FetchResult:
    final_url: str
    status_code: int
    headers: dict[str, str]
    raw_bytes: bytes
    encoding: str
    encoding_source: str
    elapsed_ms: int


@dataclass
class Paragraph:
    index: int
    kind: str
    text: str
    char_count: int = 0
    sentence_count: int = 0
    avg_sentence_len: float = 0.0
    effective_word_count: int = 0
    punctuation_count: int = 0
    link_count: int = 0
    length_bucket: str = "短段"


@dataclass
class LinkItem:
    url: str
    anchor_text: str
    domain: str
    is_internal: bool


@dataclass
class ImageItem:
    src: str
    alt: str
    domain: str


@dataclass
class PageDocument:
    title: str
    description: str
    lang: str
    main_text: str
    paragraphs: list[Paragraph] = field(default_factory=list)
    links: list[LinkItem] = field(default_factory=list)
    images: list[ImageItem] = field(default_factory=list)
    headings: list[str] = field(default_factory=list)


@dataclass
class WaterfallStage:
    name: str
    delta: int
    remaining: int


@dataclass
class CleanTextResult:
    clean_text: str
    tokens_before: list[str]
    tokens_valid: list[str]
    word_freq: Counter[str]
    waterfall: list[WaterfallStage]


@dataclass
class MetricsBundle:
    stats: dict[str, Any]
    word_freq: pd.DataFrame
    paragraphs: pd.DataFrame
    domains: pd.DataFrame
    links: pd.DataFrame
    images: pd.DataFrame
    timeline_words: dict[str, list[tuple[str, int]]]
    paragraph_models: list[Paragraph]


@dataclass
class AnalysisResult:
    source_mode: str
    source_name: str
    options: AnalysisOptions
    fetch: FetchResult | None
    document: PageDocument
    raw_bytes: bytes
    clean_text: str
    encoding: str
    encoding_source: str
    stats: dict[str, Any]
    word_freq: pd.DataFrame
    waterfall: list[WaterfallStage]
    paragraphs: pd.DataFrame
    domains: pd.DataFrame
    links: pd.DataFrame
    images: pd.DataFrame
    timeline_words: dict[str, list[tuple[str, int]]]
    warnings: list[str]
    analyzed_at: str
    elapsed_ms: int
