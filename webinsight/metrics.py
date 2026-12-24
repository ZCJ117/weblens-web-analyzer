"""Aggregate statistics and table construction for analysis results."""
from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import replace

import pandas as pd

from .cleaner import clean_text, count_effective_words
from .models import (
    AnalysisOptions,
    CleanTextResult,
    MetricsBundle,
    PageDocument,
    Paragraph,
)

SENTENCE_END_RE = re.compile(r"[。！？!?]+|\.(?=\s|$)")
KIND_LABELS = {"heading": "标题", "paragraph": "正文", "list": "列表", "quote": "引用"}
WORD_COLUMNS = ["排名", "词语", "次数", "占比(%)"]
DOMAIN_COLUMNS = ["域名", "数量", "占比(%)"]
PARAGRAPH_COLUMNS = ["序号", "类型", "长度分组", "字符数", "句子数", "平均句长", "有效词数", "标点数", "链接数", "文本"]
LINK_COLUMNS = ["序号", "链接文本", "地址", "域名", "是否站内"]
IMAGE_COLUMNS = ["序号", "alt 文本", "图片地址", "域名"]


def _char_count(text: str) -> int:
    return len("".join(text.split()))


def _sentence_count(text: str) -> int:
    if not text.strip():
        return 0
    return max(1, len(SENTENCE_END_RE.findall(text)))


def _punctuation_count(text: str) -> int:
    return sum(1 for char in text if unicodedata.category(char).startswith("P"))


def _length_bucket(char_count: int) -> str:
    if char_count < 80:
        return "短段"
    if char_count <= 200:
        return "中段"
    return "长段"


def _word_freq_dataframe(tokens_valid: list[str], total: int) -> pd.DataFrame:
    from collections import Counter

    counts = Counter(tokens_valid)
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    rows = [
        {
            "排名": rank,
            "词语": word,
            "次数": count,
            "占比(%)": round(count / total * 100, 2) if total else 0.0,
        }
        for rank, (word, count) in enumerate(ordered, start=1)
    ]
    return pd.DataFrame(rows, columns=WORD_COLUMNS)


def _paragraphs_dataframe(models: list[Paragraph]) -> pd.DataFrame:
    rows = [
        {
            "序号": p.index,
            "类型": KIND_LABELS.get(p.kind, p.kind),
            "长度分组": p.length_bucket,
            "字符数": p.char_count,
            "句子数": p.sentence_count,
            "平均句长": p.avg_sentence_len,
            "有效词数": p.effective_word_count,
            "标点数": p.punctuation_count,
            "链接数": p.link_count,
            "文本": p.text,
        }
        for p in models
    ]
    return pd.DataFrame(rows, columns=PARAGRAPH_COLUMNS)


def _domains_dataframe(document: PageDocument) -> pd.DataFrame:
    if not document.links:
        return pd.DataFrame(columns=DOMAIN_COLUMNS)
    counts: dict[str, int] = {}
    for link in document.links:
        counts[link.domain] = counts.get(link.domain, 0) + 1
    total = sum(counts.values())
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    top, rest = ordered[:6], ordered[6:]
    rows = [
        {"域名": domain, "数量": count, "占比(%)": round(count / total * 100, 2)}
        for domain, count in top
    ]
    if rest:
        other_count = sum(count for _, count in rest)
        rows.append({"域名": "其他", "数量": other_count, "占比(%)": round(other_count / total * 100, 2)})
    return pd.DataFrame(rows, columns=DOMAIN_COLUMNS)


def _links_dataframe(document: PageDocument) -> pd.DataFrame:
    rows = [
        {
            "序号": index,
            "链接文本": link.anchor_text,
            "地址": link.url,
            "域名": link.domain,
            "是否站内": "是" if link.is_internal else "否",
        }
        for index, link in enumerate(document.links, start=1)
    ]
    return pd.DataFrame(rows, columns=LINK_COLUMNS)


def _images_dataframe(document: PageDocument) -> pd.DataFrame:
    rows = [
        {"序号": index, "alt 文本": image.alt, "图片地址": image.src, "域名": image.domain}
        for index, image in enumerate(document.images, start=1)
    ]
    return pd.DataFrame(rows, columns=IMAGE_COLUMNS)


def _timeline_words(
    paragraphs: list[Paragraph],
    options: AnalysisOptions,
) -> dict[str, list[tuple[str, int]]]:
    if not paragraphs:
        return {}
    total = len(paragraphs)
    if total < 3:
        segments = [("全文", paragraphs)]
    else:
        first_cut = total // 3
        second_cut = (2 * total) // 3
        segments = [
            ("开篇", paragraphs[:first_cut]),
            ("中段", paragraphs[first_cut:second_cut]),
            ("结尾", paragraphs[second_cut:]),
        ]
    result: dict[str, list[tuple[str, int]]] = {}
    for label, group in segments:
        group_text = " ".join(p.text for p in group)
        segment_result = clean_text(group_text, options)
        ordered = sorted(segment_result.word_freq.items(), key=lambda item: (-item[1], item[0]))[:10]
        result[label] = ordered
    return result


def build_metrics(
    document: PageDocument,
    clean_result: CleanTextResult,
    page_url: str,
    options: AnalysisOptions,
) -> MetricsBundle:
    del page_url  # kept for interface stability; URL-dependent stats are in fetch/document
    enriched: list[Paragraph] = []
    for paragraph in document.paragraphs:
        chars = _char_count(paragraph.text)
        sentences = _sentence_count(paragraph.text)
        enriched.append(
            replace(
                paragraph,
                char_count=chars,
                sentence_count=sentences,
                avg_sentence_len=round(chars / sentences, 2) if sentences else 0.0,
                effective_word_count=count_effective_words(paragraph.text, options),
                punctuation_count=_punctuation_count(paragraph.text),
                length_bucket=_length_bucket(chars),
            )
        )

    total_chars = sum(p.char_count for p in enriched)
    stats = {
        "char_count": total_chars,
        "paragraph_count": len(enriched),
        "sentence_count": sum(p.sentence_count for p in enriched),
        "valid_word_count": len(clean_result.tokens_valid),
        "unique_word_count": len(clean_result.word_freq),
        "link_count": len(document.links),
        "image_count": len(document.images),
        "reading_minutes": max(1, math.ceil(total_chars / 400)) if total_chars else 0,
    }
    return MetricsBundle(
        stats=stats,
        word_freq=_word_freq_dataframe(clean_result.tokens_valid, len(clean_result.tokens_valid)),
        paragraphs=_paragraphs_dataframe(enriched),
        domains=_domains_dataframe(document),
        links=_links_dataframe(document),
        images=_images_dataframe(document),
        timeline_words=_timeline_words(enriched, options),
        paragraph_models=enriched,
    )
