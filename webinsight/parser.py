"""BeautifulSoup-based extraction of page structure."""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit, urlunsplit

from bs4 import BeautifulSoup, Tag

from .errors import EmptyContentError
from .models import ImageItem, LinkItem, PageDocument, Paragraph

STRIP_TAGS = (
    "script", "style", "noscript", "template", "svg", "iframe",
    "nav", "header", "footer", "aside", "form", "button",
)
BLOCK_TAGS = ("h1", "h2", "h3", "h4", "p", "li", "blockquote")
KIND_MAP = {
    "h1": "heading", "h2": "heading", "h3": "heading", "h4": "heading",
    "p": "paragraph", "li": "list", "blockquote": "quote",
}
SKIP_LINK_PREFIXES = ("javascript:", "mailto:", "tel:", "data:", "blob:")


def _norm(text: str | None) -> str:
    return " ".join((text or "").split())


def _resolve_url(base_url: str, href: str | None) -> tuple[str, str] | None:
    if not href:
        return None
    href = href.strip()
    if not href or href.startswith("#") or href.lower().startswith(SKIP_LINK_PREFIXES):
        return None
    try:
        absolute = urljoin(base_url, href)
        parts = urlsplit(absolute)
        hostname = parts.hostname
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https") or not hostname:
        return None
    clean_url = urlunsplit((parts.scheme.lower(), parts.netloc, parts.path or "/", parts.query, ""))
    return clean_url, hostname.lower()


def _extract_links(soup: BeautifulSoup, base_url: str, page_host: str) -> list[LinkItem]:
    links: list[LinkItem] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        resolved = _resolve_url(base_url, anchor.get("href"))
        if resolved is None:
            continue
        url, domain = resolved
        if url in seen:
            continue
        seen.add(url)
        anchor_text = _norm(anchor.get_text(" ")) or _norm(anchor.get("title")) or url
        is_internal = domain == page_host or (bool(page_host) and domain.endswith("." + page_host))
        links.append(LinkItem(url=url, anchor_text=anchor_text, domain=domain, is_internal=is_internal))
    return links


def _extract_images(soup: BeautifulSoup, base_url: str) -> list[ImageItem]:
    images: list[ImageItem] = []
    seen: set[str] = set()
    for img in soup.find_all("img"):
        raw_src = img.get("src") or img.get("data-src")
        resolved = _resolve_url(base_url, raw_src)
        if resolved is None:
            continue
        src, domain = resolved
        if src in seen:
            continue
        seen.add(src)
        images.append(ImageItem(src=src, alt=_norm(img.get("alt")), domain=domain))
    return images


def _select_content_root(soup: BeautifulSoup) -> Tag:
    for selector in ("article", "main", "[role=main]"):
        found = soup.select_one(selector)
        if found is not None:
            return found
    best: Tag | None = None
    best_score = 0
    for candidate in soup.find_all(["div", "section"]):
        score = sum(len(_norm(block.get_text(" "))) for block in candidate.find_all(list(BLOCK_TAGS)))
        if score > best_score:
            best, best_score = candidate, score
    if best is not None:
        return best
    return soup.body or soup


def _extract_paragraphs(root: Tag) -> list[Paragraph]:
    paragraphs: list[Paragraph] = []
    previous: str | None = None
    for element in root.find_all(list(BLOCK_TAGS)):
        if not isinstance(element, Tag):
            continue
        if element.name in ("li", "blockquote") and element.find(["p", "li", "blockquote"]):
            continue
        text = _norm(element.get_text(" "))
        if not text or text == previous:
            continue
        if len(text) < 10 and element.name not in ("h1", "h2", "h3", "h4"):
            continue
        previous = text
        link_count = len(element.find_all("a", href=True))
        paragraphs.append(
            Paragraph(index=len(paragraphs) + 1, kind=KIND_MAP[element.name], text=text, link_count=link_count)
        )
    if not paragraphs:
        text = _norm(root.get_text(" "))
        if text:
            paragraphs.append(
                Paragraph(index=1, kind="paragraph", text=text, link_count=len(root.find_all("a", href=True)))
            )
    return paragraphs


def parse_html(html: str, base_url: str) -> PageDocument:
    soup = BeautifulSoup(html, "html.parser")
    try:
        page_host = (urlsplit(base_url).hostname or "").lower()
    except ValueError:
        page_host = ""

    lang = _norm(soup.html.get("lang")) if soup.html else ""
    title = _norm(soup.title.get_text(" ")) if soup.title else ""
    first_h1 = soup.find("h1")
    h1_text = _norm(first_h1.get_text(" ")) if first_h1 else ""
    title = title or h1_text or page_host or "未命名页面"

    description = ""
    meta_desc = soup.find("meta", attrs={"name": re.compile(r"^description$", re.IGNORECASE)})
    if meta_desc and meta_desc.get("content"):
        description = _norm(meta_desc.get("content"))
    if not description:
        og_desc = soup.find("meta", attrs={"property": "og:description"})
        if og_desc and og_desc.get("content"):
            description = _norm(og_desc.get("content"))

    headings: list[str] = []
    for heading in soup.find_all(["h1", "h2", "h3", "h4"]):
        text = _norm(heading.get_text(" "))
        if text and text not in headings:
            headings.append(text)

    links = _extract_links(soup, base_url, page_host)
    images = _extract_images(soup, base_url)

    content_soup = BeautifulSoup(html, "html.parser")
    for tag in content_soup.find_all(list(STRIP_TAGS)):
        tag.decompose()
    root = _select_content_root(content_soup)
    paragraphs = _extract_paragraphs(root)
    if not paragraphs:
        raise EmptyContentError(
            "未提取到可用正文",
            "页面可能依赖 JavaScript 渲染或不是文章型页面，请更换公开网页或使用内置离线样例",
        )
    main_text = "\n".join(p.text for p in paragraphs)
    return PageDocument(
        title=title,
        description=description,
        lang=lang,
        main_text=main_text,
        paragraphs=paragraphs,
        links=links,
        images=images,
        headings=headings,
    )
