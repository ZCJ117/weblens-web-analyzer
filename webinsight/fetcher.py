"""Fetching, encoding detection and decoding helpers."""
from __future__ import annotations

import codecs
import re
import time
from collections.abc import Mapping
from urllib.parse import urljoin

import chardet
import requests

from .errors import (
    BlockedURLError,
    ContentTooLargeError,
    FetchError,
    InvalidURLError,
    UnsupportedContentError,
    WebLensError,
)
from .models import FetchResult
from .url_safety import resolve_and_validate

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


REQUEST_HEADERS = {
    "User-Agent": "WebLens/1.0 (Educational Course Project)",
    "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.1",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.5",
}
REDIRECT_STATUSES = {301, 302, 303, 307, 308}


def _get_with_retry(session: requests.Session, url: str, sleep, validator=None) -> requests.Response:
    for attempt in range(2):
        try:
            response = session.get(
                url,
                headers=REQUEST_HEADERS,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
                allow_redirects=False,
                stream=True,
            )
        except requests.ConnectionError as exc:
            if attempt == 0:
                sleep(0.5)
                if validator is not None:
                    validator(url)
                continue
            raise FetchError("无法连接到目标网站", "请检查网址是否正确，或稍后重试") from exc
        except requests.Timeout as exc:
            raise FetchError("请求目标网站超时", "请稍后重试，或改用内置离线样例") from exc
        except requests.RequestException as exc:
            raise FetchError("抓取网页时发生网络错误", "请检查网址是否正确，或稍后重试") from exc

        if response.status_code >= 500 and attempt == 0:
            response.close()
            sleep(0.5)
            if validator is not None:
                validator(url)
            continue
        return response
    raise FetchError("无法连接到目标网站", "请检查网址是否正确，或稍后重试")


def fetch_html(
    url: str,
    *,
    resolver=resolve_and_validate,
    session_factory=requests.Session,
    sleep=time.sleep,
) -> FetchResult:
    started = time.perf_counter()
    current_url = resolver(url)
    visited = {current_url}
    session = session_factory()
    try:
        session.trust_env = False
        response = None
        for hop in range(MAX_REDIRECTS + 1):
            response = _get_with_retry(session, current_url, sleep, validator=resolver)
            status = response.status_code
            if status in REDIRECT_STATUSES:
                location = response.headers.get("Location") or response.headers.get("location")
                response.close()
                if not location:
                    raise FetchError("目标网站返回了无效的重定向", "请稍后重试或更换公开网页")
                if hop >= MAX_REDIRECTS:
                    raise FetchError("目标网站重定向次数过多", "请更换可直接访问的公开网页")
                next_url = urljoin(current_url, location)
                next_validated = resolver(next_url)
                if next_validated in visited:
                    raise FetchError("目标网站存在重定向循环", "请更换可直接访问的公开网页")
                visited.add(next_validated)
                current_url = next_validated
                continue
            break

        if response is None:
            raise FetchError("目标网站没有返回响应", "请稍后重试")

        headers = {key.lower(): value for key, value in response.headers.items()}
        content_type = headers.get("content-type", "")
        mime = content_type.split(";", 1)[0].strip().lower()
        status = response.status_code

        if status in (401, 403, 429):
            response.close()
            raise FetchError(
                f"目标网站拒绝访问（HTTP {status}）",
                "目标页面可能需要登录或存在反爬限制，请更换公开网页或使用内置离线样例",
            )
        if status == 404:
            response.close()
            raise FetchError("目标页面不存在（HTTP 404）", "请检查网址是否输入正确")
        if status >= 400:
            response.close()
            raise FetchError(f"目标网站返回错误（HTTP {status}）", "请稍后重试或更换其他公开网页")
        if mime not in ALLOWED_CONTENT_TYPES:
            response.close()
            raise UnsupportedContentError(
                f"不支持的内容类型：{mime or '未知'}",
                "仅支持 HTML 网页，不支持 PDF、图片、JSON 或 API",
            )

        chunks: list[bytes] = []
        total = 0
        try:
            for chunk in response.iter_content(chunk_size=64 * 1024):
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_RESPONSE_BYTES:
                    raise ContentTooLargeError("页面内容超过 3 MiB 限制", "请更换内容更小的网页")
                chunks.append(chunk)
        except requests.RequestException as exc:
            raise FetchError("读取网页内容失败", "请稍后重试，或改用内置离线样例") from exc
        finally:
            response.close()

        raw = b"".join(chunks)
        encoding, encoding_source = detect_encoding(raw, headers)
        return FetchResult(
            final_url=current_url,
            status_code=status,
            headers={"content-type": content_type},
            raw_bytes=raw,
            encoding=encoding,
            encoding_source=encoding_source,
            elapsed_ms=int((time.perf_counter() - started) * 1000),
        )
    finally:
        session.close()
