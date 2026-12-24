"""Fetching, encoding detection and decoding helpers."""
from __future__ import annotations

import codecs
import re
from collections.abc import Mapping

import chardet

CONNECT_TIMEOUT = 5
READ_TIMEOUT = 15
MAX_REDIRECTS = 3
MAX_RESPONSE_BYTES = 3 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"text/html", "application/xhtml+xml"}

_CHARSET_RE = re.compile(r"charset\s*=\s*['\"]?([A-Za-z0-9._-]+)", re.IGNORECASE)
_META_CHARSET_RE = re.compile(rb"<meta[^>]+charset\s*=\s*[\"']?\s*([A-Za-z0-9._-]+)", re.IGNORECASE)
_ENCODING_ALIASES = {
    "gb2312": "gb18030",
    "gbk": "gb18030",
    "gb_2312-80": "gb18030",
    "x-gbk": "gb18030",
    "utf8": "utf-8",
}


def _normalize_encoding(name: str | None) -> str | None:
    if not name:
        return None
    cleaned = name.strip().strip("\"'").lower()
    cleaned = _ENCODING_ALIASES.get(cleaned, cleaned)
    try:
        codecs.lookup(cleaned)
    except LookupError:
        return None
    return cleaned


def _header_charset(headers: Mapping[str, str] | None) -> str | None:
    if not headers:
        return None
    content_type = ""
    for key, value in headers.items():
        if key.lower() == "content-type":
            content_type = value or ""
            break
    match = _CHARSET_RE.search(content_type)
    return _normalize_encoding(match.group(1)) if match else None


def _bom_encoding(raw: bytes) -> str | None:
    if raw.startswith(codecs.BOM_UTF32_LE) or raw.startswith(codecs.BOM_UTF32_BE):
        return "utf-32"
    if raw.startswith(codecs.BOM_UTF8):
        return "utf-8-sig"
    if raw.startswith(codecs.BOM_UTF16_LE) or raw.startswith(codecs.BOM_UTF16_BE):
        return "utf-16"
    return None


def _meta_charset(raw: bytes) -> str | None:
    head = raw[:4096]
    match = _META_CHARSET_RE.search(head)
    if not match:
        return None
    declared = match.group(1).decode("ascii", errors="ignore")
    return _normalize_encoding(declared)


def detect_encoding(raw: bytes, headers: Mapping[str, str] | None = None) -> tuple[str, str]:
    candidates: list[tuple[str, str]] = []
    header_encoding = _header_charset(headers)
    if header_encoding:
        candidates.append((header_encoding, "响应头"))
    bom_encoding = _bom_encoding(raw)
    if bom_encoding:
        candidates.append((bom_encoding, "BOM"))
    meta_encoding = _meta_charset(raw)
    if meta_encoding:
        candidates.append((meta_encoding, "HTML meta"))

    detected = chardet.detect(raw[:65536])
    chardet_encoding = _normalize_encoding(detected.get("encoding"))
    if chardet_encoding and (detected.get("confidence") or 0.0) >= 0.5:
        candidates.append((chardet_encoding, "chardet"))

    seen: set[str] = set()
    for encoding, source in candidates:
        if encoding in seen:
            continue
        seen.add(encoding)
        try:
            raw.decode(encoding)
            return encoding, source
        except (UnicodeDecodeError, LookupError):
            continue
    for encoding in ("utf-8", "gb18030"):
        try:
            raw.decode(encoding)
            return encoding, "兜底"
        except UnicodeDecodeError:
            continue
    return "utf-8", "兜底替换"


def decode_html(raw: bytes, headers: Mapping[str, str] | None = None) -> tuple[str, str, str]:
    encoding, source = detect_encoding(raw, headers)
    try:
        text = raw.decode(encoding)
    except (UnicodeDecodeError, LookupError):
        text = raw.decode(encoding, errors="replace")
        source = f"{source}（容错解码）"
    return text, encoding, source
