"""Text cleaning, stopword filtering, jieba tokenization and word counts."""
from __future__ import annotations

import html
import logging
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

import jieba

from .models import AnalysisOptions, CleanTextResult, WaterfallStage

jieba.setLogLevel(logging.WARNING)

DEFAULT_STOPWORDS_PATH = Path(__file__).resolve().parents[1] / "data" / "stopwords_zh.txt"

_URL_RE = re.compile(
    r"(?:https?://|www\.)[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+", re.IGNORECASE
)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_NON_WORD_RE = re.compile(r"[^\w一-鿿]+", re.UNICODE)
_UNDERSCORE_RE = re.compile(r"_+")
_MEANINGFUL_RE = re.compile(r"[A-Za-z一-鿿0-9]")


def has_meaningful_text(text: str) -> bool:
    return bool(_MEANINGFUL_RE.search(text or ""))


@lru_cache(maxsize=8)
def load_stopwords(path: str | None = None) -> frozenset[str]:
    target = Path(path) if path else DEFAULT_STOPWORDS_PATH
    if not target.exists():
        return frozenset()
    words: set[str] = set()
    for line in target.read_text(encoding="utf-8").splitlines():
        word = line.strip()
        if not word or word.startswith("#"):
            continue
        words.add(word.lower())
    return frozenset(words)


def build_clean_text(text: str) -> str:
    cleaned = html.unescape(text or "")
    cleaned = _URL_RE.sub(" ", cleaned)
    cleaned = _EMAIL_RE.sub(" ", cleaned)
    cleaned = _NON_WORD_RE.sub(" ", cleaned)
    cleaned = _UNDERSCORE_RE.sub(" ", cleaned)
    cleaned = cleaned.lower()
    return " ".join(cleaned.split())


def _filter_tokens(
    tokens: list[str],
    options: AnalysisOptions,
    stopwords: frozenset[str],
) -> tuple[list[str], list[str], list[str]]:
    if options.remove_stopwords:
        after_builtin = [token for token in tokens if token not in stopwords]
    else:
        after_builtin = list(tokens)
    custom = options.custom_stopwords
    after_custom = [token for token in after_builtin if token not in custom]
    after_length = [
        token
        for token in after_custom
        if len(token) >= options.min_word_len and not token.isdigit()
    ]
    return after_builtin, after_custom, after_length


def clean_text(
    text: str,
    options: AnalysisOptions,
    stopwords: frozenset[str] | None = None,
) -> CleanTextResult:
    clean = build_clean_text(text)
    tokens_before = [token for token in jieba.lcut(clean) if token.strip()]
    active_stopwords = load_stopwords() if stopwords is None else stopwords
    after_builtin, after_custom, valid = _filter_tokens(tokens_before, options, active_stopwords)
    waterfall = [
        WaterfallStage(name="原始词元", delta=0, remaining=len(tokens_before)),
        WaterfallStage(name="去内置停用词", delta=len(after_builtin) - len(tokens_before), remaining=len(after_builtin)),
        WaterfallStage(name="去自定义停用词", delta=len(after_custom) - len(after_builtin), remaining=len(after_custom)),
        WaterfallStage(name="过短词与纯数字", delta=len(valid) - len(after_custom), remaining=len(valid)),
        WaterfallStage(name="最终有效词", delta=0, remaining=len(valid)),
    ]
    return CleanTextResult(
        clean_text=clean,
        tokens_before=tokens_before,
        tokens_valid=valid,
        word_freq=Counter(valid),
        waterfall=waterfall,
    )


def count_effective_words(
    text: str,
    options: AnalysisOptions,
    stopwords: frozenset[str] | None = None,
) -> int:
    clean = build_clean_text(text)
    if not clean:
        return 0
    tokens = [token for token in jieba.lcut(clean) if token.strip()]
    active_stopwords = load_stopwords() if stopwords is None else stopwords
    return len(_filter_tokens(tokens, options, active_stopwords)[2])
