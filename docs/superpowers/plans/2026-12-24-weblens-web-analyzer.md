# WebLens 网页内容采集与可视化分析平台 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 严格按课程文档完成一个“输入公开网页 URL → 抓取解析 → 清洗分词 → 可视化 → 导出”的 Streamlit 应用，上线到 GitHub 与 Streamlit Community Cloud，并交付课程设计报告、答辩 PPT 和讲稿。

**Architecture:** Streamlit 界面层只负责输入、状态和展示；`pipeline.py` 串联安全抓取、编码识别、BeautifulSoup 解析、文本清洗、指标计算和图表数据构造；业务模块不依赖 Streamlit，图表构造函数为纯函数，离线样例与在线 URL 共用后半段管线。

**Tech Stack:** Python 3.13（兼容 3.11+）、requests、beautifulsoup4、chardet、jieba、pandas、streamlit、streamlit-echarts、matplotlib、seaborn、pyecharts、pytest；部署使用 GitHub 与 Streamlit Community Cloud。

**Spec:** `docs/superpowers/specs/2026-12-24-weblens-web-analyzer-design.md`

## Global Constraints

- 工作目录：`C:\Users\86178\Desktop\作业\实训`，分支 `main`，每个任务完成后提交一次。
- 使用本地虚拟环境：`python -m venv .venv`；后续命令统一用 `.venv/Scripts/python.exe` 或先 `source .venv/Scripts/activate`。
- 仅支持公开 `http/https`、80/443 端口、HTML 页面；仅 GET；超时 `(5, 15)` 秒；重定向最多 3 跳；响应上限 3 MiB；手动逐跳校验 URL 与 IP。
- 抓取到的文本绝不使用 `unsafe_allow_html=True` 渲染；写入自定义 HTML 前必须 `html.escape`。
- 业务模块（`webinsight/` 下除 `ui/` 与 `app.py` 外）不得导入 `streamlit`。
- 图表配色与 tooltip 规则在 Task 9 开始前调用 `dataviz` skill 复核；前端视觉方向在 Task 14 开始前调用 `frontend-design` skill 确定。
- 测试默认不访问真实网络；真实网络测试用 `@pytest.mark.live` 标记并默认跳过。
- 不在仓库或日志中保存任何 GitHub/Streamlit 凭据、Cookie 或密码。
- 每完成一个任务运行对应 pytest 子集，全部通过再 commit；提交信息结尾加 `Co-Authored-By: Claude Code <noreply@anthropic.com>`。

---

## File Map（最终文件职责）

| 路径 | 职责 |
|---|---|
| `app.py` | Streamlit 入口：初始化页面、侧边栏、调用分析、渲染结果与错误 |
| `requirements.txt` / `packages.txt` | Python 依赖；云端中文字体包 |
| `.streamlit/config.toml` | Streamlit 主题与基础配置 |
| `pytest.ini` | pytest 路径、live 标记与默认参数 |
| `webinsight/errors.py` | 带中文提示与建议的异常体系 |
| `webinsight/models.py` | 分析选项、文档、段落、结果等 dataclass |
| `webinsight/url_safety.py` | URL 语法规范化、DNS 解析与私网 IP 拦截 |
| `webinsight/fetcher.py` | 流式 GET、逐跳重定向、状态码/类型/大小限制、编码识别 |
| `webinsight/parser.py` | BeautifulSoup 提取标题、正文块、链接、图片 |
| `webinsight/cleaner.py` | 正则清洗、停用词、jieba 分词、Counter 词频与漏斗 |
| `webinsight/metrics.py` | 段落指标、域名占比、三段词频、摘要统计 |
| `webinsight/pipeline.py` | `analyze_url` / `analyze_html` / `analyze_sample` 编排 |
| `webinsight/storage.py` | CSV/JSON/TXT 字节生成、文件名、运行目录落盘 |
| `webinsight/cli.py` | 命令行入口与产物导出 |
| `webinsight/charts/echarts_options.py` | ECharts option 纯函数 |
| `webinsight/charts/seaborn_charts.py` | Seaborn 直方图、回归图、成对图 |
| `webinsight/charts/pyecharts_charts.py` | ECharts 词云内联 HTML、Pyecharts Timeline、独立 HTML 导出 |
| `webinsight/assets/vendor/` | ECharts 5.5.1、echarts-wordcloud 2.1.0 与许可证 |
| `webinsight/ui/*.py` | 样式、侧边栏、结果头、6 个标签页 |
| `data/stopwords_zh.txt` | 内置中英文停用词 |
| `data/samples/` | 自建离线样例 HTML 与 `sources.json` |
| `tests/` | 单元测试、夹具、AppTest 冒烟测试 |
| `scripts/fetch_vendor_assets.py` | 从 npmmirror 获取并校验固定版本前端资源 |
| `scripts/build_diagrams.py` | 生成架构图与数据流图 PNG |
| `scripts/build_slides.py` | 生成答辩 PPT |
| `docker` | 不使用；仅本地与 Streamlit Cloud |
| `docs/` | 设计、计划、报告、PPT、讲稿、截图 |

---

### Task 1: 项目骨架、依赖与本地前端资源

**Files:**
- Create: `.gitignore`, `requirements.txt`, `packages.txt`, `pytest.ini`, `.streamlit/config.toml`
- Create: `scripts/fetch_vendor_assets.py`, `tests/test_vendor_assets.py`
- Create: `webinsight/__init__.py`, `webinsight/assets/vendor/`（由脚本生成）
- Create: `data/runs/.gitkeep`

**Interfaces:**
- Consumes: 无
- Produces: 可运行的 venv、pytest 配置、`webinsight/assets/vendor/echarts.min.js` 与 `echarts-wordcloud.min.js`

- [ ] **Step 1: 创建虚拟环境并安装依赖**

Run:
```bash
cd "/c/Users/86178/Desktop/作业/实训"
python -m venv .venv
.venv/Scripts/python.exe -m pip install --upgrade pip
.venv/Scripts/python.exe -m pip install "requests>=2.32,<3" "beautifulsoup4>=4.12,<5" "chardet>=5.2,<6" "jieba>=0.42.1,<1" "pandas>=2.2,<3" "matplotlib>=3.9,<4" "seaborn>=0.13,<1" "pyecharts>=2.0.6,<3" "streamlit>=1.40,<2" "streamlit-echarts>=0.4.0,<1" "pytest>=8.3,<10"
```
Expected: 安装成功，`.venv/Scripts/python.exe -c "import streamlit, streamlit_echarts, pyecharts, seaborn, jieba, chardet, bs4, requests, pandas, pytest"` 无报错。

- [ ] **Step 2: 写入项目配置文件**

`.gitignore`：
```gitignore
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.streamlit/secrets.toml
.env
.local/
data/runs/*
!data/runs/.gitkeep
docs/screenshots/*.tmp
*.log
.DS_Store
```

`requirements.txt`：
```text
streamlit>=1.40,<2
streamlit-echarts>=0.4.0,<1
requests>=2.32,<3
beautifulsoup4>=4.12,<5
chardet>=5.2,<6
jieba>=0.42.1,<1
pandas>=2.2,<3
matplotlib>=3.9,<4
seaborn>=0.13,<1
pyecharts>=2.0.6,<3
pytest>=8.3,<10
```

`packages.txt`：
```text
fonts-noto-cjk
```

`pytest.ini`：
```ini
[pytest]
testpaths = tests
addopts = -q -m "not live"
markers =
    live: tests that access the real network (skipped by default)
```

`.streamlit/config.toml`：
```toml
[theme]
base = "light"
primaryColor = "#0F766E"
backgroundColor = "#FAF8F3"
secondaryBackgroundColor = "#F1EFE8"
textColor = "#1F2937"
font = "sans serif"

[server]
headless = true

[browser]
gatherUsageStats = false
```

- [ ] **Step 3: 写失败的 vendor 资源测试**

`tests/test_vendor_assets.py`：
```python
from pathlib import Path

VENDOR = Path(__file__).resolve().parents[1] / "webinsight" / "assets" / "vendor"


def test_vendor_assets_are_present():
    minimum_sizes = {
        "echarts.min.js": 500_000,
        "echarts-wordcloud.min.js": 20_000,
        "LICENSE-echarts.txt": 500,
        "LICENSE-echarts-wordcloud.txt": 200,
    }
    for name, minimum in minimum_sizes.items():
        path = VENDOR / name
        assert path.exists(), f"missing vendor file: {name}"
        assert path.stat().st_size >= minimum, f"{name} looks truncated"

    echarts_head = (VENDOR / "echarts.min.js").read_text(encoding="utf-8", errors="ignore")[:5000].lower()
    assert "echarts" in echarts_head or "apache" in echarts_head
    wordcloud_text = (VENDOR / "echarts-wordcloud.min.js").read_text(encoding="utf-8", errors="ignore")
    assert "wordcloud" in wordcloud_text.lower()
```

- [ ] **Step 4: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_vendor_assets.py -v`
Expected: FAIL，提示 `missing vendor file: echarts.min.js`。

- [ ] **Step 5: 编写 vendor 获取脚本并下载资源**

`webinsight/__init__.py`：
```python
"""WebLens 网页内容采集与可视化分析平台。"""

__version__ = "1.0.0"
```

`scripts/fetch_vendor_assets.py`：
```python
"""Download pinned ECharts assets from npmmirror and place them in the package."""
from __future__ import annotations

import io
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "webinsight" / "assets" / "vendor"

ECHARTS_TGZ = "https://registry.npmmirror.com/echarts/-/echarts-5.5.1.tgz"
WORDCLOUD_TGZ = "https://registry.npmmirror.com/echarts-wordcloud/-/echarts-wordcloud-2.1.0.tgz"

DOWNLOADS = [
    (ECHARTS_TGZ, "package/dist/echarts.min.js", "echarts.min.js"),
    (ECHARTS_TGZ, "package/LICENSE", "LICENSE-echarts.txt"),
    (ECHARTS_TGZ, "package/NOTICE", "NOTICE-echarts.txt"),
    (WORDCLOUD_TGZ, "package/dist/echarts-wordcloud.min.js", "echarts-wordcloud.min.js"),
]

WORDCLOUD_LICENSE = """echarts-wordcloud 2.1.0
Source: https://github.com/ecomfe/echarts-wordcloud
License: ISC

Copyright (c) echarts-wordcloud contributors

Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted, provided that the above
copyright notice and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
"""


def main() -> int:
    VENDOR.mkdir(parents=True, exist_ok=True)
    cache: dict[str, bytes] = {}
    for tgz_url, member_name, dest_name in DOWNLOADS:
        if tgz_url not in cache:
            with urllib.request.urlopen(tgz_url, timeout=60) as response:
                cache[tgz_url] = response.read()
        with tarfile.open(fileobj=io.BytesIO(cache[tgz_url]), mode="r:gz") as tf:
            try:
                member = tf.getmember(member_name)
            except KeyError:
                if dest_name == "NOTICE-echarts.txt":
                    print(f"skip optional {member_name}")
                    continue
                raise
            extracted = tf.extractfile(member)
            if extracted is None:
                raise RuntimeError(f"invalid archive member: {member_name}")
            (VENDOR / dest_name).write_bytes(extracted.read())
        print(f"wrote {VENDOR / dest_name} ({((VENDOR / dest_name).stat().st_size):,} bytes)")
    (VENDOR / "LICENSE-echarts-wordcloud.txt").write_text(WORDCLOUD_LICENSE, encoding="utf-8")
    print(f"wrote {VENDOR / 'LICENSE-echarts-wordcloud.txt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Run:
```bash
.venv/Scripts/python.exe scripts/fetch_vendor_assets.py
mkdir -p data/runs && touch data/runs/.gitkeep
```
Expected: 输出写入的资源文件路径，脚本退出码 0（若 npm 包不含 NOTICE 会打印 `skip optional`，不影响后续测试）。

- [ ] **Step 6: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_vendor_assets.py -v`
Expected: PASS。

- [ ] **Step 7: 提交**

```bash
git add .gitignore requirements.txt packages.txt pytest.ini .streamlit/config.toml scripts/fetch_vendor_assets.py tests/test_vendor_assets.py webinsight/__init__.py webinsight/assets/vendor data/runs/.gitkeep
git commit -m "chore: 初始化项目配置与本地图表资源

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 2: 数据模型与异常体系

**Files:**
- Create: `tests/test_models.py`
- Create: `webinsight/errors.py`, `webinsight/models.py`

**Interfaces:**
- Consumes: 无
- Produces:
  - `AnalysisOptions(top_n=15, min_word_len=2, remove_stopwords=True, custom_stopwords=frozenset(), theme="LIGHT")`
  - `FetchResult`, `Paragraph`, `LinkItem`, `ImageItem`, `PageDocument`, `WaterfallStage`, `CleanTextResult`, `MetricsBundle`, `AnalysisResult`
  - `WebLensError(message, suggestion)` 及 6 个子类

- [ ] **Step 1: 写失败的测试**

`tests/test_models.py`：
```python
import pytest

from webinsight.errors import BlockedURLError, WebLensError
from webinsight.models import AnalysisOptions, Paragraph, WaterfallStage


def test_error_exposes_message_and_suggestion():
    err = BlockedURLError("不能访问内网", "请换公开网址")
    assert isinstance(err, WebLensError)
    assert err.message == "不能访问内网"
    assert err.suggestion == "请换公开网址"
    assert str(err) == "不能访问内网"


def test_options_defaults_and_custom_stopwords_are_normalized():
    opts = AnalysisOptions(custom_stopwords=frozenset({"  测试 ", "Test", ""}))
    assert opts.top_n == 15
    assert opts.min_word_len == 2
    assert opts.remove_stopwords is True
    assert opts.theme == "LIGHT"
    assert opts.custom_stopwords == frozenset({"测试", "test"})


@pytest.mark.parametrize("kwargs", [{"top_n": 9}, {"top_n": 31}, {"min_word_len": 0}, {"theme": "UNKNOWN"}])
def test_options_reject_invalid_values(kwargs):
    with pytest.raises(ValueError):
        AnalysisOptions(**kwargs)


def test_paragraph_has_zero_metric_defaults():
    p = Paragraph(index=1, kind="paragraph", text="测试文本内容足够长")
    assert p.char_count == 0
    assert p.sentence_count == 0
    assert p.length_bucket == "短段"


def test_waterfall_stage_stores_delta_and_remaining():
    stage = WaterfallStage(name="去内置停用词", delta=-10, remaining=90)
    assert stage.delta == -10
    assert stage.remaining == 90
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_models.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.errors'`。

- [ ] **Step 3: 实现异常体系**

`webinsight/errors.py`：
```python
"""User-facing error hierarchy for WebLens."""
from __future__ import annotations


class WebLensError(Exception):
    def __init__(self, message: str, suggestion: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.suggestion = suggestion


class InvalidURLError(WebLensError):
    pass


class BlockedURLError(WebLensError):
    pass


class FetchError(WebLensError):
    pass


class UnsupportedContentError(WebLensError):
    pass


class ContentTooLargeError(WebLensError):
    pass


class EmptyContentError(WebLensError):
    pass
```

- [ ] **Step 4: 实现数据模型**

`webinsight/models.py`：
```python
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
```

- [ ] **Step 5: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_models.py -v`
Expected: PASS。

- [ ] **Step 6: 提交**

```bash
git add tests/test_models.py webinsight/errors.py webinsight/models.py
git commit -m "feat: 添加共享数据模型与用户可见异常

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 3: URL 安全校验与 SSRF 防护

**Files:**
- Create: `tests/test_url_safety.py`
- Create: `webinsight/url_safety.py`

**Interfaces:**
- Consumes: `InvalidURLError`, `BlockedURLError`, `FetchError`
- Produces:
  - `validate_url_syntax(url: str) -> str`
  - `is_public_ip(address: str) -> bool`
  - `resolve_and_validate(url: str, resolver=None) -> str`

- [ ] **Step 1: 写失败的测试**

`tests/test_url_safety.py`：
```python
import socket

import pytest

from webinsight.errors import BlockedURLError, FetchError, InvalidURLError
from webinsight.url_safety import is_public_ip, resolve_and_validate, validate_url_syntax


def _resolver_with(addresses):
    calls = []

    def resolver(host, port, type=None, **kwargs):
        calls.append((host, port))
        infos = []
        for address in addresses:
            family = socket.AF_INET6 if ":" in address else socket.AF_INET
            infos.append((family, socket.SOCK_STREAM, 6, "", (address, port)))
        return infos

    return resolver, calls


def test_validate_url_normalizes_host_and_removes_fragment():
    normalized = validate_url_syntax("  HTTPS://Example.COM:443/a/../b?q=1#frag ")
    assert normalized == "https://example.com:443/a/../b?q=1"


def test_validate_url_adds_root_path_and_keeps_query():
    assert validate_url_syntax("http://example.com?x=1") == "http://example.com/?x=1"


@pytest.mark.parametrize(
    "url",
    ["", "   ", "ftp://example.com/file", "javascript:alert(1)", "http://user:pass@example.com/", "http://example.com:8080/", "http://" + "a" * 2050],
)
def test_validate_url_rejects_bad_syntax(url):
    with pytest.raises((InvalidURLError, BlockedURLError)):
        validate_url_syntax(url)


@pytest.mark.parametrize("url", ["http://localhost/", "http://127.0.0.1/", "http://10.0.0.5/", "http://[::1]/", "http://169.254.169.254/"])
def test_private_literal_hosts_are_blocked(url):
    with pytest.raises(BlockedURLError):
        validate_url_syntax(url)


@pytest.mark.parametrize(
    "address,expected",
    [
        ("8.8.8.8", True),
        ("1.1.1.1", True),
        ("10.0.0.1", False),
        ("172.16.0.1", False),
        ("192.168.1.1", False),
        ("127.0.0.1", False),
        ("169.254.169.254", False),
        ("0.0.0.0", False),
        ("::1", False),
        ("fc00::1", False),
        ("::ffff:127.0.0.1", False),
        ("100.64.0.1", False),
    ],
)
def test_is_public_ip(address, expected):
    assert is_public_ip(address) is expected


def test_resolve_and_validate_accepts_public_dns_result():
    resolver, calls = _resolver_with(["93.184.216.34"])
    normalized = resolve_and_validate("https://example.com/path", resolver=resolver)
    assert normalized == "https://example.com/path"
    assert calls == [("example.com", 443)]


def test_resolve_and_validate_rejects_private_dns_result():
    resolver, _ = _resolver_with(["93.184.216.34", "10.0.0.8"])
    with pytest.raises(BlockedURLError):
        resolve_and_validate("https://evil.example/", resolver=resolver)


def test_resolve_and_validate_maps_dns_failure_to_fetch_error():
    def broken_resolver(host, port, type=None, **kwargs):
        raise socket.gaierror("name not known")

    with pytest.raises(FetchError) as exc_info:
        resolve_and_validate("https://missing.example/", resolver=broken_resolver)
    assert "无法解析" in exc_info.value.message
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_url_safety.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.url_safety'`。

- [ ] **Step 3: 实现 URL 安全模块**

`webinsight/url_safety.py`：
```python
"""URL syntax validation and SSRF protection."""
from __future__ import annotations

import ipaddress
import socket
from typing import Callable, Iterable
from urllib.parse import urlsplit, urlunsplit

from .errors import BlockedURLError, FetchError, InvalidURLError

ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_PORTS = {80, 443}
MAX_URL_LENGTH = 2048
BLOCKED_HOST_SUFFIXES = (".localhost", ".local", ".internal")

ResolverInfo = tuple
Resolver = Callable[..., Iterable[ResolverInfo]]


def is_public_ip(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return bool(
        ip.is_global
        and not ip.is_private
        and not ip.is_loopback
        and not ip.is_link_local
        and not ip.is_multicast
        and not ip.is_reserved
        and not ip.is_unspecified
    )


def _format_host(host: str) -> str:
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        try:
            return host.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise InvalidURLError("域名格式无效", "请检查网址中的域名是否正确") from exc
    if ip.version == 6:
        return f"[{ip.compressed}]"
    return ip.compressed


def validate_url_syntax(url: str) -> str:
    if not isinstance(url, str):
        raise InvalidURLError("网址格式无效", "请输入完整的 http(s) 网址")
    candidate = url.strip()
    if not candidate:
        raise InvalidURLError("请输入要分析的网址", "例如：https://example.com/article")
    if len(candidate) > MAX_URL_LENGTH:
        raise InvalidURLError("网址过长", "请使用较短的公开网页地址")

    parsed = urlsplit(candidate)
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise InvalidURLError("仅支持 http 或 https 网页地址", "请检查网址是否以 http:// 或 https:// 开头")
    if parsed.username is not None or parsed.password is not None:
        raise BlockedURLError("网址中不能包含用户名或密码", "请只粘贴公开网页地址")
    if "%" in parsed.netloc:
        raise BlockedURLError("网址主机格式不受支持", "请使用普通的域名或 IP 地址")

    raw_host = parsed.hostname
    if not raw_host:
        raise InvalidURLError("网址缺少域名", "请检查网址是否完整")
    host = raw_host.rstrip(".").lower()
    if not host:
        raise InvalidURLError("网址缺少域名", "请检查网址是否完整")
    if host == "localhost" or host.endswith(BLOCKED_HOST_SUFFIXES):
        raise BlockedURLError("出于安全考虑，不能访问本机或内网地址", "请使用公开可访问的网页地址")

    try:
        ip_literal = ipaddress.ip_address(host)
    except ValueError:
        ip_literal = None
    if ip_literal is not None and not is_public_ip(str(ip_literal)):
        raise BlockedURLError("出于安全考虑，不能访问内网或本机地址", "请使用公开可访问的网页地址")

    try:
        port = parsed.port
    except ValueError as exc:
        raise InvalidURLError("网址端口格式无效", "请检查网址中的端口") from exc
    if port is not None and port not in ALLOWED_PORTS:
        raise BlockedURLError("仅支持 80 或 443 端口", "请使用常见端口的公开网页地址")

    netloc = _format_host(host)
    if port is not None:
        netloc = f"{netloc}:{port}"
    path = parsed.path or "/"
    return urlunsplit((scheme, netloc, path, parsed.query, ""))


def resolve_and_validate(url: str, resolver: Resolver | None = None) -> str:
    normalized = validate_url_syntax(url)
    parsed = urlsplit(normalized)
    host = parsed.hostname or ""
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    resolve = resolver or socket.getaddrinfo
    try:
        infos = resolve(host, port, type=socket.SOCK_STREAM)
    except (socket.gaierror, OSError, UnicodeError) as exc:
        raise FetchError("域名无法解析", "请检查网址是否正确，或稍后重试") from exc

    addresses: list[str] = []
    for info in infos or []:
        try:
            address = info[4][0]
        except (IndexError, TypeError):
            continue
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise FetchError("域名无法解析", "请检查网址是否正确，或稍后重试")

    for address in addresses:
        if not is_public_ip(address):
            raise BlockedURLError("出于安全考虑，不能访问内网或本机地址", "请使用公开可访问的网页地址")
    return normalized
```

- [ ] **Step 4: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_url_safety.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add tests/test_url_safety.py webinsight/url_safety.py
git commit -m "feat: 添加 URL 校验与 SSRF 防护

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 4: 编码识别与解码

**Files:**
- Create: `tests/test_fetcher_encoding.py`
- Create: `webinsight/fetcher.py`（本任务只含编码函数与常量）

**Interfaces:**
- Consumes: `FetchResult`（Task 2）
- Produces:
  - `detect_encoding(raw: bytes, headers: Mapping[str, str]) -> tuple[str, str]`
  - `decode_html(raw: bytes, headers: Mapping[str, str]) -> tuple[str, str, str]`

- [ ] **Step 1: 写失败的测试**

`tests/test_fetcher_encoding.py`：
```python
import codecs

from webinsight.fetcher import decode_html, detect_encoding


def test_header_charset_takes_priority_and_gbk_maps_to_gb18030():
    text = "中文编码测试页面内容"
    raw = text.encode("gbk")
    encoding, source = detect_encoding(raw, {"Content-Type": "text/html; charset=gbk"})
    assert encoding == "gb18030"
    assert source == "响应头"
    decoded, enc, src = decode_html(raw, {"Content-Type": "text/html; charset=gbk"})
    assert decoded == text
    assert enc == "gb18030"
    assert src == "响应头"


def test_bom_is_detected():
    raw = codecs.BOM_UTF8 + "带 BOM 的页面".encode("utf-8")
    encoding, source = detect_encoding(raw, {})
    assert encoding == "utf-8-sig"
    assert source == "BOM"
    decoded, _, _ = decode_html(raw, {})
    assert decoded == "带 BOM 的页面"


def test_meta_charset_is_used_when_header_missing():
    text = "这是通过 meta 声明的 GBK 编码内容，用于验证自动识别。"
    html = f'<html><head><meta charset="gb2312"></head><body>{text}</body></html>'.encode("gbk")
    decoded, enc, src = decode_html(html, {})
    assert decoded == html.decode("gb18030")
    assert enc == "gb18030"
    assert src == "HTML meta"


def test_chardet_is_used_when_no_declaration():
    text = "这是一段没有声明编码的中文文本，用来让 chardet 识别出正确的字符集。" * 4
    raw = text.encode("utf-8")
    decoded, enc, src = decode_html(raw, {"Content-Type": "text/html"})
    assert decoded == text
    assert enc == "utf-8"
    assert src == "chardet"


def test_invalid_declared_charset_falls_back_to_utf8():
    raw = "回退到 UTF-8 解码".encode("utf-8")
    decoded, enc, src = decode_html(raw, {"Content-Type": "text/html; charset=not-a-real-charset"})
    assert decoded == "回退到 UTF-8 解码"
    assert enc == "utf-8"
    assert src in {"chardet", "兜底"}
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_fetcher_encoding.py -v`
Expected: FAIL，`ImportError: cannot import name 'decode_html'`。

- [ ] **Step 3: 实现编码识别与解码**

`webinsight/fetcher.py`（本任务版本）：
```python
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_fetcher_encoding.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add tests/test_fetcher_encoding.py webinsight/fetcher.py
git commit -m "feat: 实现编码识别与解码

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 5: 安全 HTTP 抓取（重定向、超时、限流、大小限制）

**Files:**
- Modify: `webinsight/fetcher.py`
- Create: `tests/test_fetcher.py`

**Interfaces:**
- Consumes: `detect_encoding`, `resolve_and_validate`, `FetchResult`, 错误类
- Produces:
  - `REQUEST_HEADERS: dict[str, str]`
  - `fetch_html(url: str, *, resolver=resolve_and_validate, session_factory=requests.Session, sleep=time.sleep) -> FetchResult`

- [ ] **Step 1: 写失败的测试**

`tests/test_fetcher.py`：
```python
import requests
import pytest

from webinsight.errors import BlockedURLError, ContentTooLargeError, FetchError, UnsupportedContentError
from webinsight.fetcher import (
    CONNECT_TIMEOUT,
    MAX_RESPONSE_BYTES,
    READ_TIMEOUT,
    fetch_html,
)


class FakeResponse:
    def __init__(self, status_code=200, headers=None, chunks=None):
        self.status_code = status_code
        self.headers = headers or {}
        self._chunks = list(chunks) if chunks is not None else [b"<html><body>ok</body></html>"]
        self.closed = False

    def iter_content(self, chunk_size=65536):
        yield from self._chunks

    def close(self):
        self.closed = True


class FakeSession:
    def __init__(self, responses=None, fail_first=None):
        self.responses = list(responses or [])
        self.calls = []
        self.fail_first = fail_first
        self.closed = False
        self.trust_env = True

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if self.fail_first is not None:
            exc = self.fail_first
            self.fail_first = None
            raise exc
        return self.responses.pop(0)

    def close(self):
        self.closed = True


def make_session(responses=None, fail_first=None):
    session = FakeSession(responses=responses, fail_first=fail_first)
    return session, lambda: session


def resolver_for(mapping):
    calls = []

    def resolver(url):
        calls.append(url)
        if url in mapping:
            target = mapping[url]
            if isinstance(target, Exception):
                raise target
            return target
        return url

    return resolver, calls


def test_fetch_html_success_sets_headers_timeout_and_encoding():
    html = "<html><head><meta charset='utf-8'></head><body>中文内容</body></html>".encode("utf-8")
    session, factory = make_session([FakeResponse(200, {"Content-Type": "text/html; charset=utf-8"}, [html[:20], html[20:]])])
    resolver, calls = resolver_for({})
    result = fetch_html("https://example.com/start", resolver=resolver, session_factory=factory, sleep=lambda _: None)

    assert result.final_url == "https://example.com/start"
    assert result.status_code == 200
    assert result.raw_bytes == html
    assert result.headers["content-type"].startswith("text/html")
    assert result.encoding == "utf-8"
    assert calls == ["https://example.com/start"]
    assert session.trust_env is False
    assert session.closed is True
    url, kwargs = session.calls[0]
    assert kwargs["timeout"] == (CONNECT_TIMEOUT, READ_TIMEOUT)
    assert kwargs["allow_redirects"] is False
    assert kwargs["stream"] is True
    assert kwargs["headers"]["Accept-Language"].startswith("zh-CN")


def test_fetch_html_follows_redirect_and_revalidates_each_hop():
    session, factory = make_session(
        [
            FakeResponse(302, {"Location": "/next"}),
            FakeResponse(301, {"Location": "https://other.example/final"}),
            FakeResponse(200, {"Content-Type": "text/html"}, [b"<html><body>final</body></html>"]),
        ]
    )
    resolver, calls = resolver_for(
        {
            "https://example.com/start": "https://example.com/start",
            "https://example.com/next": "https://example.com/next",
            "https://other.example/final": "https://other.example/final",
        }
    )
    result = fetch_html("https://example.com/start", resolver=resolver, session_factory=factory, sleep=lambda _: None)
    assert result.final_url == "https://other.example/final"
    assert calls == [
        "https://example.com/start",
        "https://example.com/next",
        "https://other.example/final",
    ]
    assert [call[0] for call in session.calls] == [
        "https://example.com/start",
        "https://example.com/next",
        "https://other.example/final",
    ]


def test_fetch_html_rejects_redirect_to_private_address():
    first = FakeResponse(302, {"Location": "http://127.0.0.1/admin"})
    session, factory = make_session([first])
    resolver, _ = resolver_for(
        {
            "https://example.com/start": "https://example.com/start",
            "http://127.0.0.1/admin": BlockedURLError("blocked", "no private"),
        }
    )
    with pytest.raises(BlockedURLError):
        fetch_html("https://example.com/start", resolver=resolver, session_factory=factory, sleep=lambda _: None)
    assert first.closed is True
    assert session.closed is True


def test_fetch_html_rejects_too_many_redirects():
    responses = [FakeResponse(302, {"Location": f"/r{i}"}) for i in range(4)]
    session, factory = make_session(responses)
    resolver, _ = resolver_for({})
    with pytest.raises(FetchError) as exc_info:
        fetch_html("https://example.com/start", resolver=resolver, session_factory=factory, sleep=lambda _: None)
    assert "重定向次数过多" in exc_info.value.message


def test_fetch_html_rejects_redirect_loop():
    session, factory = make_session([FakeResponse(302, {"Location": "/start"})])
    resolver, _ = resolver_for({})
    with pytest.raises(FetchError) as exc_info:
        fetch_html("https://example.com/start", resolver=resolver, session_factory=factory, sleep=lambda _: None)
    assert "循环" in exc_info.value.message


def test_fetch_html_reports_403_with_offline_sample_hint():
    session, factory = make_session([FakeResponse(403, {"Content-Type": "text/html"})])
    resolver, _ = resolver_for({})
    with pytest.raises(FetchError) as exc_info:
        fetch_html("https://example.com/start", resolver=resolver, session_factory=factory, sleep=lambda _: None)
    assert "拒绝访问" in exc_info.value.message
    assert "离线样例" in exc_info.value.suggestion
    assert session.closed is True


def test_fetch_html_rejects_non_html_content_type():
    session, factory = make_session([FakeResponse(200, {"Content-Type": "application/pdf"})])
    resolver, _ = resolver_for({})
    with pytest.raises(UnsupportedContentError) as exc_info:
        fetch_html("https://example.com/file.pdf", resolver=resolver, session_factory=factory, sleep=lambda _: None)
    assert "application/pdf" in exc_info.value.message


def test_fetch_html_aborts_when_response_exceeds_limit():
    big_chunk = b"x" * (MAX_RESPONSE_BYTES + 1)
    response = FakeResponse(200, {"Content-Type": "text/html"}, [big_chunk])
    session, factory = make_session([response])
    resolver, _ = resolver_for({})
    with pytest.raises(ContentTooLargeError):
        fetch_html("https://example.com/big", resolver=resolver, session_factory=factory, sleep=lambda _: None)
    assert response.closed is True


def test_fetch_html_retries_once_on_5xx_then_succeeds():
    session, factory = make_session(
        [
            FakeResponse(502, {"Content-Type": "text/html"}),
            FakeResponse(200, {"Content-Type": "text/html; charset=utf-8"}, [b"<html><body>ok</body></html>"]),
        ]
    )
    resolver, resolver_calls = resolver_for({})
    sleeps = []
    result = fetch_html(
        "https://example.com/start",
        resolver=resolver,
        session_factory=factory,
        sleep=sleeps.append,
    )
    assert result.status_code == 200
    assert len(session.calls) == 2
    assert sleeps == [0.5]
    assert resolver_calls == ["https://example.com/start", "https://example.com/start"]


def test_fetch_html_retries_once_on_connection_error_then_fails():
    session, factory = make_session([], fail_first=requests.ConnectionError("boom"))
    resolver, _ = resolver_for({})
    sleeps = []
    with pytest.raises(FetchError) as exc_info:
        fetch_html(
            "https://example.com/start",
            resolver=resolver,
            session_factory=factory,
            sleep=sleeps.append,
        )
    assert "无法连接" in exc_info.value.message
    assert len(session.calls) == 2
    assert sleeps == [0.5]


def test_fetch_html_maps_timeout_without_retry():
    session, factory = make_session([], fail_first=requests.Timeout("slow"))
    resolver, _ = resolver_for({})
    with pytest.raises(FetchError) as exc_info:
        fetch_html("https://example.com/start", resolver=resolver, session_factory=factory, sleep=lambda _: None)
    assert "超时" in exc_info.value.message
    assert len(session.calls) == 1
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_fetcher.py -v`
Expected: FAIL，`ImportError: cannot import name 'fetch_html'`。

- [ ] **Step 3: 实现 fetch_html**

在 `webinsight/fetcher.py` 顶部补充导入：
```python
import time
from urllib.parse import urljoin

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
```

在文件末尾追加：
```python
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_fetcher.py tests/test_fetcher_encoding.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add tests/test_fetcher.py webinsight/fetcher.py
git commit -m "feat: 实现带安全校验的流式网页抓取

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 6: BeautifulSoup 页面解析

**Files:**
- Create: `tests/test_parser.py`
- Create: `webinsight/parser.py`

**Interfaces:**
- Consumes: `EmptyContentError`, `PageDocument`, `Paragraph`, `LinkItem`, `ImageItem`
- Produces: `parse_html(html: str, base_url: str) -> PageDocument`

- [ ] **Step 1: 写失败的测试**

`tests/test_parser.py`：
```python
import pytest

from webinsight.errors import EmptyContentError
from webinsight.parser import parse_html

ARTICLE_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <title> 测试文章标题 </title>
  <meta name="description" content="用于测试的页面描述">
</head>
<body>
  <nav><a href="/nav">导航链接</a><a href="#top">顶部</a></nav>
  <article>
    <h1>主标题</h1>
    <p>第一段正文内容足够长，用于测试解析效果。<a href="/detail">详情</a></p>
    <p>第一段正文内容足够长，用于测试解析效果。<a href="/detail">详情</a></p>
    <h2>小标题</h2>
    <p>第二段内容包含一个图片说明以及更多文字信息。<a href="https://other.org/x">外部</a></p>
    <ul>
      <li>列表项一，长度超过十个字符</li>
      <li>列表项二，长度也超过十个字符</li>
    </ul>
    <blockquote>引用块中的文字长度也超过十个字符。</blockquote>
    <img src="/pic.jpg" alt="示例图片">
    <img src="/pic.jpg" alt="重复图片">
    <a href="mailto:test@example.com">邮件</a>
    <a href="javascript:void(0)">脚本</a>
  </article>
  <footer>页脚信息不应该出现在正文当中</footer>
  <script>var hidden = "脚本内容";</script>
</body>
</html>
"""


def test_parse_html_extracts_title_content_blocks_links_and_images():
    doc = parse_html(ARTICLE_HTML, "https://example.com/posts/1/")
    assert doc.title == "测试文章标题"
    assert doc.description == "用于测试的页面描述"
    assert doc.lang == "zh-CN"
    assert doc.headings == ["主标题", "小标题"]

    assert "第一段正文内容" in doc.main_text
    assert "导航链接" not in doc.main_text
    assert "页脚信息" not in doc.main_text
    assert "脚本内容" not in doc.main_text

    duplicates = [p for p in doc.paragraphs if "第一段正文内容" in p.text]
    assert len(duplicates) == 1
    kinds = {p.kind for p in doc.paragraphs}
    assert kinds == {"heading", "paragraph", "list", "quote"}
    first_paragraph = next(p for p in doc.paragraphs if p.text.startswith("第一段正文内容"))
    assert first_paragraph.link_count == 1

    urls = [link.url for link in doc.links]
    assert urls == ["https://example.com/nav", "https://example.com/detail", "https://other.org/x"]
    assert doc.links[0].is_internal is True
    assert doc.links[2].is_internal is False
    assert doc.links[1].anchor_text == "详情"

    assert len(doc.images) == 1
    assert doc.images[0].src == "https://example.com/pic.jpg"
    assert doc.images[0].alt == "示例图片"
    assert doc.images[0].domain == "example.com"


def test_parse_html_falls_back_to_single_paragraph_when_no_block_tags():
    html = "<html><body><div>只有一段没有段落标签的正文内容</div></body></html>"
    doc = parse_html(html, "https://example.com/")
    assert len(doc.paragraphs) == 1
    assert doc.paragraphs[0].text == "只有一段没有段落标签的正文内容"
    assert doc.paragraphs[0].kind == "paragraph"


def test_parse_html_falls_back_to_h1_then_hostname_for_title():
    with_h1 = "<html><body><h1>唯一标题</h1><p>这是一段足够长的正文内容。</p></body></html>"
    doc = parse_html(with_h1, "https://example.com/a")
    assert doc.title == "唯一标题"

    no_title = "<html><body><p>这是一段足够长的正文内容。</p></body></html>"
    doc2 = parse_html(no_title, "https://Example.com/a")
    assert doc2.title == "example.com"


def test_parse_html_raises_on_empty_content():
    html = "<html><body><nav>只有导航内容</nav><script>var x = 1;</script></body></html>"
    with pytest.raises(EmptyContentError) as exc_info:
        parse_html(html, "https://example.com/")
    assert "未提取到可用正文" in exc_info.value.message
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_parser.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.parser'`。

- [ ] **Step 3: 实现解析模块**

`webinsight/parser.py`：
```python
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
    absolute = urljoin(base_url, href)
    parts = urlsplit(absolute)
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        return None
    clean_url = urlunsplit((parts.scheme.lower(), parts.netloc, parts.path or "/", parts.query, ""))
    return clean_url, parts.hostname.lower()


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
        if len(text) < 10 or text == previous:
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
    page_host = (urlsplit(base_url).hostname or "").lower()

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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_parser.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add tests/test_parser.py webinsight/parser.py
git commit -m "feat: 实现网页正文、链接与图片解析

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 7: 文本清洗、停用词、jieba 分词与漏斗

**Files:**
- Create: `data/stopwords_zh.txt`
- Create: `tests/test_cleaner.py`
- Create: `webinsight/cleaner.py`

**Interfaces:**
- Consumes: `AnalysisOptions`, `CleanTextResult`, `WaterfallStage`
- Produces:
  - `build_clean_text(text: str) -> str`
  - `has_meaningful_text(text: str) -> bool`
  - `load_stopwords(path=None) -> frozenset[str]`
  - `clean_text(text: str, options: AnalysisOptions, stopwords=None) -> CleanTextResult`
  - `count_effective_words(text: str, options: AnalysisOptions, stopwords=None) -> int`

- [ ] **Step 1: 写失败的测试**

`tests/test_cleaner.py`：
```python
import pytest

from webinsight.cleaner import (
    build_clean_text,
    clean_text,
    count_effective_words,
    has_meaningful_text,
    load_stopwords,
)
from webinsight.models import AnalysisOptions


def test_build_clean_text_removes_noise_and_lowercases():
    raw = "Hello,  World! 访问 https://example.com 或 mail@test.com，版本 2024 年。"
    assert build_clean_text(raw) == "hello world 访问 或 版本 2024 年"


def test_default_stopwords_file_contains_common_words():
    stopwords = load_stopwords()
    assert "的" in stopwords
    assert "the" in stopwords
    assert "和" in stopwords


def test_has_meaningful_text():
    assert has_meaningful_text("这里有一段中文") is True
    assert has_meaningful_text("abc") is True
    assert has_meaningful_text("12345") is True
    assert has_meaningful_text("，。！？ ——") is False
    assert has_meaningful_text("   ") is False


def test_clean_text_filters_in_order_and_waterfall_is_conserved():
    options = AnalysisOptions(min_word_len=2, remove_stopwords=True, custom_stopwords=frozenset({"数据"}))
    result = clean_text(
        "数据 分析 的 the a 123 ， 分析 平台 数据",
        options,
        stopwords=frozenset({"的", "the"}),
    )
    assert result.tokens_valid == ["分析", "分析", "平台"]
    assert result.word_freq["分析"] == 2
    assert result.word_freq["平台"] == 1

    stages = result.waterfall
    assert [stage.name for stage in stages] == [
        "原始词元", "去内置停用词", "去自定义停用词", "过短词与纯数字", "最终有效词",
    ]
    assert [stage.delta for stage in stages] == [0, -2, -2, -2, 0]
    assert [stage.remaining for stage in stages] == [9, 7, 5, 3, 3]
    assert len(result.tokens_before) == stages[-1].remaining - sum(s.delta for s in stages[1:-1])


def test_clean_text_without_builtin_stopword_filter_still_applies_custom_and_length():
    options = AnalysisOptions(min_word_len=2, remove_stopwords=False, custom_stopwords=frozenset({"数据"}))
    result = clean_text(
        "数据 分析 的 the a 123 ， 分析 平台 数据",
        options,
        stopwords=frozenset({"的", "the"}),
    )
    assert result.tokens_valid == ["分析", "the", "分析", "平台"]
    assert [stage.delta for stage in result.waterfall] == [0, 0, -2, -3, 0]
    assert result.waterfall[-1].remaining == 4


def test_clean_text_handles_empty_and_numeric_only_text():
    options = AnalysisOptions()
    empty = clean_text("", options, stopwords=frozenset())
    assert empty.tokens_valid == []
    assert empty.word_freq == {}
    numeric = clean_text("123 456", options, stopwords=frozenset())
    assert numeric.clean_text == "123 456"
    assert numeric.tokens_valid == []


def test_clean_text_default_stopwords_are_applied_unless_explicitly_passed():
    options = AnalysisOptions(min_word_len=1, remove_stopwords=True, custom_stopwords=frozenset())
    result = clean_text("的 the", options)
    assert result.tokens_valid == []


def test_count_effective_words_matches_filtered_count():
    options = AnalysisOptions(min_word_len=2, remove_stopwords=True, custom_stopwords=frozenset())
    assert count_effective_words("数据 分析 的 平台", options, stopwords=frozenset({"的"})) == 3
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_cleaner.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.cleaner'`。

- [ ] **Step 3: 写入停用词表**

`data/stopwords_zh.txt`：
```text
# 中文常用停用词（课程项目自建精简表）
的
了
和
是
在
就
都
而
及
与
着
或
一个
没有
我们
你们
他们
这
那
也
很
到
说
要
去
可以
以及
但是
因为
所以
如果
一个
一些
这个
那个
自己
什么
怎么
已经
还是
进行
通过
关于
对于
由于
其中
the
a
an
and
or
of
to
in
on
for
with
is
are
was
were
be
been
it
this
that
these
those
as
at
by
from
we
you
they
he
she
i
```

- [ ] **Step 4: 实现清洗与分词模块**

`webinsight/cleaner.py`：
```python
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

_WS_RE = re.compile(r"\s+")
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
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
```

- [ ] **Step 5: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_cleaner.py -v`
Expected: PASS。若 jieba 对个别英文/数字切分与预期不同，优先让测试词句更简单并保持过滤顺序与漏斗守恒不变，不要放宽业务断言。

- [ ] **Step 6: 提交**

```bash
git add data/stopwords_zh.txt tests/test_cleaner.py webinsight/cleaner.py
git commit -m "feat: 实现文本清洗、停用词与词频统计

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 8: 指标、段落表、域名占比与三段词频

**Files:**
- Create: `tests/test_metrics.py`
- Create: `webinsight/metrics.py`

**Interfaces:**
- Consumes: `clean_text`, `count_effective_words`, 模型类
- Produces:
  - `build_metrics(document: PageDocument, clean_result: CleanTextResult, page_url: str, options: AnalysisOptions) -> MetricsBundle`

- [ ] **Step 1: 写失败的测试**

`tests/test_metrics.py`：
```python
from webinsight.cleaner import clean_text
from webinsight.metrics import build_metrics
from webinsight.models import AnalysisOptions, ImageItem, LinkItem, PageDocument, Paragraph


def _paragraph(index, text, kind="paragraph"):
    return Paragraph(index=index, kind=kind, text=text)


def _document(paragraphs, links=None, images=None):
    return PageDocument(
        title="测试文档",
        description="",
        lang="zh-CN",
        main_text="\n".join(p.text for p in paragraphs),
        paragraphs=paragraphs,
        links=links or [],
        images=images or [],
    )


def test_build_metrics_summary_and_paragraph_table():
    paragraphs = [
        _paragraph(1, "短段落内容。"),
        _paragraph(2, "这是一个中等的段落，用来测试句子数量和长度分组，" * 4 + "仍然属于同一句话。这里有第二句话！"),
        _paragraph(3, "长" * 220 + "。"),
    ]
    options = AnalysisOptions(min_word_len=1, remove_stopwords=False, custom_stopwords=frozenset())
    doc = _document(paragraphs)
    clean = clean_text(doc.main_text, options, stopwords=frozenset())
    bundle = build_metrics(doc, clean, "https://example.com/", options)

    assert bundle.stats["paragraph_count"] == 3
    assert bundle.stats["char_count"] == sum(p.char_count for p in bundle.paragraph_models)
    assert bundle.stats["valid_word_count"] == len(clean.tokens_valid)
    assert bundle.stats["unique_word_count"] == len(clean.word_freq)
    assert bundle.stats["reading_minutes"] >= 1

    table = bundle.paragraphs
    assert list(table.columns) == ["序号", "类型", "长度分组", "字符数", "句子数", "平均句长", "有效词数", "标点数", "链接数", "文本"]
    assert list(table["长度分组"]) == ["短段", "中段", "长段"]
    second = bundle.paragraph_models[1]
    assert second.sentence_count == 2
    assert second.avg_sentence_len == round(second.char_count / 2, 2)
    assert second.effective_word_count > 0

    word_table = bundle.word_freq
    assert list(word_table.columns) == ["排名", "词语", "次数", "占比(%)"]
    assert word_table["次数"].is_monotonic_decreasing


def test_domains_are_grouped_top_six_plus_other():
    links = []
    domains = [f"d{i}.example.com" for i in range(1, 9)]
    for index in range(30):
        domain = domains[index % 8]
        links.append(LinkItem(url=f"https://{domain}/p{index}", anchor_text="link", domain=domain, is_internal=False))
    options = AnalysisOptions(min_word_len=1, remove_stopwords=False)
    doc = _document([_paragraph(1, "一段足够长的正文内容。")], links=links)
    clean = clean_text(doc.main_text, options, stopwords=frozenset())
    bundle = build_metrics(doc, clean, "https://example.com/", options)

    assert list(bundle.domains.columns) == ["域名", "数量", "占比(%)"]
    assert len(bundle.domains) == 7
    assert bundle.domains.iloc[-1]["域名"] == "其他"
    assert sum(bundle.domains["数量"]) == len(links)
    assert bundle.domains["数量"].iloc[:-1].is_monotonic_decreasing
    assert abs(bundle.domains["占比(%)"].sum() - 100.0) < 0.2
    assert bundle.links.iloc[0]["是否站内"] == "否"
    assert len(bundle.images) == 0


def test_domains_without_links_returns_empty_table_with_columns():
    options = AnalysisOptions(min_word_len=1, remove_stopwords=False)
    doc = _document([_paragraph(1, "一段足够长的正文内容。")])
    clean = clean_text(doc.main_text, options, stopwords=frozenset())
    bundle = build_metrics(doc, clean, "https://example.com/", options)
    assert bundle.domains.empty
    assert list(bundle.domains.columns) == ["域名", "数量", "占比(%)"]
    assert bundle.links.empty
    assert list(bundle.links.columns) == ["序号", "链接文本", "地址", "域名", "是否站内"]
    assert bundle.images.empty
    assert list(bundle.images.columns) == ["序号", "alt 文本", "图片地址", "域名"]


def test_timeline_words_split_three_segments_and_single_segment_fallback():
    paragraphs = [
        _paragraph(1, "苹果 香蕉 城市 阅读。"),
        _paragraph(2, "阅读 阅读 城市 公园。"),
        _paragraph(3, "公园 苹果 苹果 阅读。"),
        _paragraph(4, "社区 社区 阅读 活动。"),
        _paragraph(5, "活动 活动 社区 公园。"),
    ]
    options = AnalysisOptions(min_word_len=2, remove_stopwords=False, custom_stopwords=frozenset())
    doc = _document(paragraphs)
    clean = clean_text(doc.main_text, options, stopwords=frozenset())
    bundle = build_metrics(doc, clean, "https://example.com/", options)
    assert list(bundle.timeline_words.keys()) == ["开篇", "中段", "结尾"]
    for items in bundle.timeline_words.values():
        assert len(items) <= 10
        assert [count for _, count in items] == sorted((count for _, count in items), reverse=True)

    doc2 = _document(paragraphs[:2])
    clean2 = clean_text(doc2.main_text, options, stopwords=frozenset())
    bundle2 = build_metrics(doc2, clean2, "https://example.com/", options)
    assert list(bundle2.timeline_words.keys()) == ["全文"]


def test_build_metrics_handles_zero_valid_tokens():
    options = AnalysisOptions(min_word_len=3, remove_stopwords=True, custom_stopwords=frozenset({"测试"}))
    doc = _document([_paragraph(1, "测试 的 the 啊")])
    clean = clean_text("测试 的 the 啊", options, stopwords=frozenset({"的", "the", "啊"}))
    bundle = build_metrics(doc, clean, "https://example.com/", options)
    assert clean.tokens_valid == []
    assert bundle.stats["valid_word_count"] == 0
    assert bundle.word_freq.empty
    assert list(bundle.word_freq.columns) == ["排名", "词语", "次数", "占比(%)"]
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_metrics.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.metrics'`。

- [ ] **Step 3: 实现指标模块**

`webinsight/metrics.py`：
```python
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_metrics.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add tests/test_metrics.py webinsight/metrics.py
git commit -m "feat: 实现段落指标、域名统计与三段词频

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 9: streamlit-echarts 图表配置（瀑布 / 词频 / 折线 / 饼图）

**Files:**
- Create: `tests/test_echarts_options.py`
- Create: `webinsight/charts/__init__.py`, `webinsight/charts/echarts_options.py`

**Interfaces:**
- Consumes: `WaterfallStage`
- Produces:
  - `PALETTE: list[str]`
  - `waterfall_option(stages: list[WaterfallStage]) -> dict`
  - `word_bar_option(words: list[tuple[str, int]], total_tokens: int) -> dict`
  - `line_option(paragraphs: pd.DataFrame) -> dict`
  - `domain_pie_option(domains: pd.DataFrame) -> dict`

开工前调用 `dataviz` skill 检查配色对比度、坐标轴、tooltip 与空数据原则；若调整 `PALETTE`，保持 8 个颜色且通过测试。

- [ ] **Step 1: 写失败的测试**

`tests/test_echarts_options.py`：
```python
import pandas as pd

from webinsight.charts.echarts_options import (
    PALETTE,
    domain_pie_option,
    line_option,
    waterfall_option,
    word_bar_option,
)
from webinsight.models import WaterfallStage


def test_waterfall_option_builds_placeholder_and_visible_bars():
    stages = [
        WaterfallStage("原始词元", 0, 100),
        WaterfallStage("去内置停用词", -20, 80),
        WaterfallStage("去自定义停用词", 0, 80),
        WaterfallStage("过短词与纯数字", -10, 70),
        WaterfallStage("最终有效词", 0, 70),
    ]
    option = waterfall_option(stages)
    assert option["tooltip"]["trigger"] == "axis"
    assert option["xAxis"]["data"] == [s.name for s in stages]
    placeholder, visible = option["series"]
    assert placeholder["data"] == [0, 80, 80, 70, 0]
    assert visible["data"][0]["value"] == 100
    assert visible["data"][0]["kind"] == "start"
    assert visible["data"][1]["value"] == 20
    assert visible["data"][1]["removed"] == 20
    assert visible["data"][1]["remaining"] == 80
    assert visible["data"][1]["kind"] == "drop"
    assert visible["data"][2]["value"] == 0
    assert visible["data"][4]["value"] == 70
    assert visible["data"][4]["kind"] == "end"


def test_word_bar_option_contains_totals_and_datazoom_only_when_long():
    option = word_bar_option([("阅读", 5), ("公园", 3)], total_tokens=10)
    assert option["yAxis"]["data"] == ["阅读", "公园"]
    assert option["yAxis"]["inverse"] is True
    assert option["tooltip"]["trigger"] == "axis"
    data = option["series"][0]["data"]
    assert data[0]["value"] == 5
    assert data[0]["total"] == 10
    assert "dataZoom" not in option

    long_option = word_bar_option([(f"词{i}", 30 - i) for i in range(25)], total_tokens=400)
    assert "dataZoom" in long_option


def test_line_option_has_two_series_and_axis_tooltip():
    frame = pd.DataFrame({"序号": [1, 2, 3], "字符数": [10, 20, 30], "有效词数": [4, 8, 12]})
    option = line_option(frame)
    assert option["tooltip"]["trigger"] == "axis"
    assert option["xAxis"]["data"] == ["1", "2", "3"]
    assert [series["name"] for series in option["series"]] == ["字符数", "有效词数"]
    assert option["series"][0]["data"] == [10, 20, 30]


def test_echarts_options_handle_empty_data_without_error():
    option = word_bar_option([], total_tokens=0)
    assert option["series"][0]["data"] == []
    line = line_option(pd.DataFrame(columns=["序号", "字符数", "有效词数"]))
    assert line["series"][0]["data"] == []
    pie = domain_pie_option(pd.DataFrame(columns=["域名", "数量", "占比(%)"]))
    assert pie["series"][0]["data"] == []


def test_domain_pie_option_maps_names_and_values():
    domains = pd.DataFrame({"域名": ["a.com", "b.com", "其他"], "数量": [7, 2, 1], "占比(%)": [70.0, 20.0, 10.0]})
    option = domain_pie_option(domains)
    assert option["tooltip"]["trigger"] == "item"
    assert option["series"][0]["type"] == "pie"
    assert option["series"][0]["data"] == [
        {"name": "a.com", "value": 7},
        {"name": "b.com", "value": 2},
        {"name": "其他", "value": 1},
    ]
    assert len(PALETTE) == 8
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_echarts_options.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.charts'`。

- [ ] **Step 3: 实现 ECharts option 构造函数**

`webinsight/charts/__init__.py`：
```python
"""Chart builders that do not perform IO or depend on Streamlit runtime."""
```

`webinsight/charts/echarts_options.py`：
```python
"""Pure ECharts option builders consumed by streamlit-echarts."""
from __future__ import annotations

from typing import Any

import pandas as pd
from streamlit_echarts import JsCode

from ..models import WaterfallStage

PALETTE = [
    "#0F766E",
    "#D97706",
    "#2563EB",
    "#BE123C",
    "#7C3AED",
    "#0891B2",
    "#65A30D",
    "#64748B",
]
TEXT_COLOR = "#1F2937"
MUTED_COLOR = "#64748B"
GRID_COLOR = "#E2E8F0"
FONT_FAMILY = "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif"

WATERFALL_TOOLTIP = JsCode(
    """
    function (params) {
      if (!params || !params.length) return '';
      var p = null;
      for (var i = 0; i < params.length; i++) {
        if (params[i].seriesName !== '占位') { p = params[i]; break; }
      }
      if (!p) return '';
      var d = p.data || {};
      if (d.kind === 'drop') {
        return p.name + '<br/>减少 ' + d.removed + ' 个词元<br/>剩余 ' + d.remaining + ' 个';
      }
      return p.name + '<br/>共 ' + d.remaining + ' 个词元';
    }
    """
)

WORD_TOOLTIP = JsCode(
    """
    function (params) {
      if (!params || !params.length) return '';
      var p = params[0];
      var total = (p.data && p.data.total) || 0;
      var pct = total > 0 ? ((p.value / total) * 100).toFixed(2) : '0.00';
      return p.name + '<br/>出现 ' + p.value + ' 次（占比 ' + pct + '%）';
    }
    """
)


def _base() -> dict[str, Any]:
    return {
        "color": list(PALETTE),
        "textStyle": {"fontFamily": FONT_FAMILY, "color": TEXT_COLOR},
        "animationDuration": 450,
    }


def waterfall_option(stages: list[WaterfallStage]) -> dict[str, Any]:
    names = [stage.name for stage in stages]
    placeholder: list[int] = []
    visible: list[dict[str, Any]] = []
    last_index = len(stages) - 1
    for index, stage in enumerate(stages):
        if index == 0:
            placeholder.append(0)
            visible.append(
                {
                    "value": stage.remaining,
                    "name": stage.name,
                    "removed": 0,
                    "remaining": stage.remaining,
                    "kind": "start",
                }
            )
        elif index == last_index:
            placeholder.append(0)
            visible.append(
                {
                    "value": stage.remaining,
                    "name": stage.name,
                    "removed": 0,
                    "remaining": stage.remaining,
                    "kind": "end",
                }
            )
        else:
            removed = abs(min(stage.delta, 0))
            placeholder.append(stage.remaining)
            visible.append(
                {
                    "value": removed,
                    "name": stage.name,
                    "removed": removed,
                    "remaining": stage.remaining,
                    "kind": "drop",
                    "itemStyle": {"color": PALETTE[1]},
                }
            )
    return {
        **_base(),
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "formatter": WATERFALL_TOOLTIP,
        },
        "grid": {"left": 20, "right": 24, "top": 24, "bottom": 16, "containLabel": True},
        "xAxis": {
            "type": "category",
            "data": names,
            "axisLabel": {"interval": 0, "color": TEXT_COLOR, "fontSize": 11},
            "axisLine": {"lineStyle": {"color": GRID_COLOR}},
            "axisTick": {"show": False},
        },
        "yAxis": {
            "type": "value",
            "name": "词元数",
            "nameTextStyle": {"color": MUTED_COLOR},
            "axisLabel": {"color": MUTED_COLOR},
            "splitLine": {"lineStyle": {"color": GRID_COLOR}},
        },
        "series": [
            {
                "name": "占位",
                "type": "bar",
                "stack": "total",
                "silent": True,
                "itemStyle": {"color": "transparent"},
                "emphasis": {"disabled": True},
                "data": placeholder,
            },
            {
                "name": "词元数",
                "type": "bar",
                "stack": "total",
                "barMaxWidth": 44,
                "itemStyle": {"color": PALETTE[0]},
                "data": visible,
            },
        ],
    }


def word_bar_option(words: list[tuple[str, int]], total_tokens: int) -> dict[str, Any]:
    names = [str(word) for word, _ in words]
    data = [{"value": int(count), "total": int(total_tokens)} for _, count in words]
    option: dict[str, Any] = {
        **_base(),
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}, "formatter": WORD_TOOLTIP},
        "grid": {"left": 16, "right": 32, "top": 16, "bottom": 20, "containLabel": True},
        "xAxis": {
            "type": "value",
            "name": "次数",
            "nameTextStyle": {"color": MUTED_COLOR},
            "axisLabel": {"color": MUTED_COLOR},
            "splitLine": {"lineStyle": {"color": GRID_COLOR}},
        },
        "yAxis": {
            "type": "category",
            "data": names,
            "inverse": True,
            "axisLabel": {"color": TEXT_COLOR, "fontSize": 12},
            "axisLine": {"lineStyle": {"color": GRID_COLOR}},
            "axisTick": {"show": False},
        },
        "series": [
            {
                "name": "出现次数",
                "type": "bar",
                "barMaxWidth": 24,
                "itemStyle": {"color": PALETTE[0], "borderRadius": [0, 4, 4, 0]},
                "emphasis": {"itemStyle": {"color": PALETTE[1]}},
                "data": data,
            }
        ],
    }
    if len(words) > 20:
        option["dataZoom"] = [
            {"type": "inside", "yAxisIndex": 0, "start": 0, "end": 100, "zoomOnMouseWheel": False, "moveOnMouseWheel": True}
        ]
    return option


def line_option(paragraphs: pd.DataFrame) -> dict[str, Any]:
    if paragraphs is None or paragraphs.empty:
        indices: list[str] = []
        chars: list[int] = []
        words: list[int] = []
    else:
        indices = [str(value) for value in paragraphs["序号"].tolist()]
        chars = [int(value) for value in paragraphs["字符数"].tolist()]
        words = [int(value) for value in paragraphs["有效词数"].tolist()]
    return {
        **_base(),
        "tooltip": {"trigger": "axis"},
        "legend": {"data": ["字符数", "有效词数"], "top": 0, "textStyle": {"color": TEXT_COLOR}},
        "grid": {"left": 16, "right": 24, "top": 40, "bottom": 24, "containLabel": True},
        "xAxis": {
            "type": "category",
            "name": "段落",
            "data": indices,
            "axisLabel": {"color": MUTED_COLOR},
            "axisLine": {"lineStyle": {"color": GRID_COLOR}},
        },
        "yAxis": {
            "type": "value",
            "name": "数量",
            "nameTextStyle": {"color": MUTED_COLOR},
            "axisLabel": {"color": MUTED_COLOR},
            "splitLine": {"lineStyle": {"color": GRID_COLOR}},
        },
        "series": [
            {
                "name": "字符数",
                "type": "line",
                "smooth": False,
                "symbolSize": 6,
                "lineStyle": {"width": 2},
                "data": chars,
            },
            {
                "name": "有效词数",
                "type": "line",
                "smooth": False,
                "symbolSize": 6,
                "lineStyle": {"width": 2},
                "data": words,
            },
        ],
    }


def domain_pie_option(domains: pd.DataFrame) -> dict[str, Any]:
    if domains is None or domains.empty:
        data: list[dict[str, Any]] = []
    else:
        data = [
            {"name": str(row["域名"]), "value": int(row["数量"])}
            for _, row in domains.iterrows()
        ]
    return {
        **_base(),
        "tooltip": {"trigger": "item", "formatter": "{b}: {c} 个（{d}%）"},
        "legend": {"type": "scroll", "bottom": 0, "textStyle": {"color": TEXT_COLOR}},
        "series": [
            {
                "name": "链接域名",
                "type": "pie",
                "radius": ["34%", "62%"],
                "center": ["50%", "44%"],
                "avoidLabelOverlap": True,
                "itemStyle": {"borderColor": "#FFFFFF", "borderWidth": 2},
                "label": {"formatter": "{b}\n{d}%", "color": TEXT_COLOR},
                "emphasis": {"scale": True, "scaleSize": 6},
                "data": data,
            }
        ],
    }
```

- [ ] **Step 4: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_echarts_options.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add tests/test_echarts_options.py webinsight/charts/__init__.py webinsight/charts/echarts_options.py
git commit -m "feat: 添加 ECharts 柱状、折线、饼图与瀑布图配置

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 10: Seaborn 直方图、回归图与成对关系图

**Files:**
- Create: `tests/test_seaborn_charts.py`
- Create: `webinsight/charts/seaborn_charts.py`

**Interfaces:**
- Consumes: 段落指标 DataFrame（列：`字符数`、`句子数`、`平均句长`、`有效词数`、`长度分组`）
- Produces:
  - `setup_chinese_font() -> str | None`
  - `sample_evenly(df: pd.DataFrame, max_n: int) -> pd.DataFrame`
  - `build_histogram(paragraph_df) -> Figure | None`
  - `build_regression(paragraph_df, max_n=60) -> tuple[Figure, float] | None`
  - `build_pairplot(paragraph_df, max_n=60) -> Figure | None`

- [ ] **Step 1: 写失败的测试**

`tests/test_seaborn_charts.py`：
```python
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import pytest

from webinsight.charts.seaborn_charts import (
    build_histogram,
    build_pairplot,
    build_regression,
    sample_evenly,
)


def _frame(count: int = 12) -> pd.DataFrame:
    rows = []
    for i in range(count):
        chars = 20 + i * 24
        sentences = 1 + i % 4
        bucket = "短段" if chars < 80 else ("中段" if chars <= 200 else "长段")
        rows.append(
            {
                "字符数": chars,
                "句子数": sentences,
                "平均句长": round(chars / sentences, 2),
                "有效词数": round(chars * 0.55, 2),
                "长度分组": bucket,
            }
        )
    return pd.DataFrame(rows)


def test_histogram_returns_figure_and_empty_returns_none():
    fig = build_histogram(_frame())
    assert fig is not None
    plt.close(fig)
    assert build_histogram(pd.DataFrame(columns=["字符数"])) is None


def test_regression_returns_figure_and_correlation():
    result = build_regression(_frame())
    assert result is not None
    fig, corr = result
    assert -1.0 <= corr <= 1.0
    assert corr > 0.99
    plt.close(fig)


def test_regression_skips_small_or_constant_data():
    assert build_regression(_frame(2)) is None
    constant = _frame(5)
    constant["有效词数"] = 1.0
    assert build_regression(constant) is None


def test_regression_uses_even_sampling_for_large_input():
    frame = _frame(100)
    frame.loc[frame.index[1::2], "有效词数"] = 0.0
    sampled = sample_evenly(frame, 60)
    expected = sampled["字符数"].corr(sampled["有效词数"])
    result = build_regression(frame)
    assert result is not None
    fig, corr = result
    assert corr == pytest.approx(float(expected), abs=1e-9)
    plt.close(fig)


def test_sample_evenly_keeps_endpoints_and_limit():
    frame = _frame(100)
    sampled = sample_evenly(frame, 60)
    assert len(sampled) == 60
    assert sampled.iloc[0]["字符数"] == frame.iloc[0]["字符数"]
    assert sampled.iloc[-1]["字符数"] == frame.iloc[-1]["字符数"]
    assert sample_evenly(_frame(5), 60).shape[0] == 5


def test_pairplot_returns_figure_and_handles_small_or_single_group():
    fig = build_pairplot(_frame(12))
    assert fig is not None
    plt.close(fig)

    single_group = _frame(4)
    single_group["长度分组"] = "短段"
    fig2 = build_pairplot(single_group)
    assert fig2 is not None
    plt.close(fig2)

    assert build_pairplot(_frame(2)) is None
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_seaborn_charts.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.charts.seaborn_charts'`。

- [ ] **Step 3: 实现 Seaborn 图表模块**

`webinsight/charts/seaborn_charts.py`：
```python
"""Seaborn figures with Chinese font fallback for Streamlit Cloud."""
from __future__ import annotations

from functools import lru_cache

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib import font_manager

FONT_CANDIDATES = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei"]
PAIR_VARS = ["字符数", "句子数", "平均句长", "有效词数"]
TEAL = "#0F766E"
AMBER = "#D97706"
INK = "#1F2937"
MUTED = "#475569"


@lru_cache(maxsize=1)
def setup_chinese_font() -> str | None:
    plt.rcParams["axes.unicode_minus"] = False
    available = {font.name for font in font_manager.fontManager.ttflist}
    for candidate in FONT_CANDIDATES:
        if candidate in available:
            plt.rcParams["font.sans-serif"] = [candidate, "DejaVu Sans"]
            return candidate
    return None


def _t(chinese: str, english: str) -> str:
    return chinese if setup_chinese_font() else english


def sample_evenly(df: pd.DataFrame, max_n: int) -> pd.DataFrame:
    if len(df) <= max_n:
        return df.copy()
    if max_n <= 1:
        return df.iloc[[0]].copy()
    indices = [round(i * (len(df) - 1) / (max_n - 1)) for i in range(max_n)]
    return df.iloc[indices].drop_duplicates().reset_index(drop=True)


def build_histogram(paragraph_df: pd.DataFrame):
    if paragraph_df is None or paragraph_df.empty:
        return None
    values = pd.to_numeric(paragraph_df["字符数"], errors="coerce").dropna()
    if values.empty:
        return None
    setup_chinese_font()
    fig, ax = plt.subplots(figsize=(7.4, 3.8), dpi=110)
    bins = min(20, max(5, len(values) // 2))
    sns.histplot(
        x=values,
        kde=len(values) >= 3 and values.nunique() > 1,
        bins=bins,
        color=TEAL,
        edgecolor="white",
        alpha=0.85,
        ax=ax,
    )
    ax.set_title(_t("段落长度分布", "Paragraph Length Distribution"), loc="left", fontsize=12, fontweight="bold", color=INK)
    ax.set_xlabel(_t("段落字符数", "Characters"), color=MUTED)
    ax.set_ylabel(_t("段落数量", "Count"), color=MUTED)
    sns.despine(ax=ax)
    fig.tight_layout()
    return fig


def build_regression(paragraph_df: pd.DataFrame, max_n: int = 60):
    if paragraph_df is None or len(paragraph_df) < 3:
        return None
    sampled = sample_evenly(paragraph_df, max_n)
    valid = pd.DataFrame(
        {
            "字符数": pd.to_numeric(sampled["字符数"], errors="coerce"),
            "有效词数": pd.to_numeric(sampled["有效词数"], errors="coerce"),
        }
    ).dropna()
    if len(valid) < 3 or valid["字符数"].nunique() < 2 or valid["有效词数"].nunique() < 2:
        return None
    corr = valid["字符数"].corr(valid["有效词数"])
    if pd.isna(corr):
        return None
    setup_chinese_font()
    fig, ax = plt.subplots(figsize=(7.4, 3.9), dpi=110)
    sns.regplot(
        data=valid,
        x="字符数",
        y="有效词数",
        ax=ax,
        ci=None,
        scatter_kws={"s": 28, "alpha": 0.6, "color": TEAL, "edgecolor": "white", "linewidth": 0.6},
        line_kws={"color": AMBER, "linewidth": 2},
    )
    title = _t(f"段落长度与有效词数回归（r = {corr:.3f}）", f"Length vs Words (r = {corr:.3f})")
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK)
    ax.set_xlabel(_t("段落字符数", "Characters"), color=MUTED)
    ax.set_ylabel(_t("有效词数", "Words"), color=MUTED)
    sns.despine(ax=ax)
    fig.tight_layout()
    return fig, float(corr)


def build_pairplot(paragraph_df: pd.DataFrame, max_n: int = 60):
    if paragraph_df is None or len(paragraph_df) < 3:
        return None
    data = sample_evenly(paragraph_df, max_n).copy()
    for column in PAIR_VARS:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data = data.dropna(subset=PAIR_VARS)
    if len(data) < 3 or data["字符数"].nunique() < 2:
        return None
    setup_chinese_font()
    use_hue = data["长度分组"].nunique() > 1
    grid = sns.pairplot(
        data,
        vars=PAIR_VARS,
        hue="长度分组" if use_hue else None,
        diag_kind="hist",
        height=1.85,
        plot_kws={"s": 18, "alpha": 0.65, "edgecolor": "white", "linewidth": 0.4},
        diag_kws={"bins": 8, "alpha": 0.75},
    )
    grid.fig.suptitle(
        _t("段落指标成对关系", "Paragraph Metric Relationships"),
        x=0.02,
        ha="left",
        y=1.015,
        fontsize=13,
        fontweight="bold",
        color=INK,
    )
    return grid.fig
```

- [ ] **Step 4: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_seaborn_charts.py -v`
Expected: PASS。若 `pairplot` 因数据分组或 Seaborn 版本报错，先用最小复现确认是 API 差异，再修正实现，不删减图表要求。

- [ ] **Step 5: 提交**

```bash
git add tests/test_seaborn_charts.py webinsight/charts/seaborn_charts.py
git commit -m "feat: 添加 Seaborn 分布、回归与成对关系图

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 11: ECharts 词云与 Pyecharts Timeline 离线渲染

**Files:**
- Create: `tests/test_pyecharts_charts.py`
- Create: `webinsight/charts/pyecharts_charts.py`

**Interfaces:**
- Consumes: `webinsight/assets/vendor/echarts.min.js`、`echarts-wordcloud.min.js`
- Produces:
  - `THEME_STYLES: dict[str, dict]`（键为 `LIGHT`/`DARK`/`MACARONS`/`CHALK`）
  - `build_wordcloud_html(words: list[tuple[str, int]], theme: str = "LIGHT", height: int = 460) -> str`
  - `build_timeline(timeline_words: dict[str, list[tuple[str, int]]], theme: str = "LIGHT") -> Timeline`
  - `build_timeline_html(timeline: Timeline, theme: str = "LIGHT", height: int = 520) -> str`
  - `export_timeline_html(timeline: Timeline, output_path: Path, theme: str = "LIGHT") -> Path`

- [ ] **Step 1: 写失败的测试**

`tests/test_pyecharts_charts.py`：
```python
import re

from webinsight.charts.pyecharts_charts import (
    THEME_STYLES,
    build_timeline,
    build_timeline_html,
    build_wordcloud_html,
    export_timeline_html,
)

WORDS = {
    "开篇": [("阅读", 5), ("城市", 3)],
    "中段": [("公园", 4), ("社区", 2)],
    "结尾": [("市民", 3), ("活动", 2)],
}
REMOTE_SCRIPT_RE = re.compile(r'<script[^>]+src=["\']https?://', re.IGNORECASE)


def test_theme_styles_cover_four_distinct_themes():
    assert set(THEME_STYLES) == {"LIGHT", "DARK", "MACARONS", "CHALK"}
    assert len({tuple(style["colors"]) for style in THEME_STYLES.values()}) == 4
    assert len({style["background"] for style in THEME_STYLES.values()}) >= 3


def test_wordcloud_html_inlines_assets_and_escapes_data():
    html = build_wordcloud_html([("阅读", 5), ("</script><b>x</b>", 2)], theme="DARK")
    assert "echarts.init" in html
    assert "wordCloud" in html
    assert "echarts-wordcloud" not in html or "wordCloud" in html
    assert REMOTE_SCRIPT_RE.search(html) is None
    assert "</script><b>x</b>" not in html
    assert "<\\/script>" in html


def test_wordcloud_html_empty_words_returns_message():
    html = build_wordcloud_html([])
    assert "暂无可展示" in html
    assert "echarts.init" not in html


def test_build_timeline_and_inline_html_use_segments_and_local_assets():
    timeline = build_timeline(WORDS, theme="MACARONS")
    html = build_timeline_html(timeline, theme="MACARONS")
    assert "baseOption" in html
    assert "options" in html
    assert "echarts.init" in html
    assert REMOTE_SCRIPT_RE.search(html) is None
    assert "segmentStyle" not in html or "timeline" in html.lower()
    dumped = timeline.dump_options()
    option_text = dumped if isinstance(dumped, str) else str(dumped)
    assert "toolbox" in option_text
    assert "saveAsImage" in option_text

    placeholder = build_timeline({}, theme="LIGHT")
    assert "baseOption" in build_timeline_html(placeholder, theme="LIGHT")


def test_export_timeline_html_replaces_remote_echarts_script(tmp_path):
    timeline = build_timeline(WORDS, theme="LIGHT")
    output = export_timeline_html(timeline, tmp_path / "timeline.html", theme="LIGHT")
    text = output.read_text(encoding="utf-8")
    assert output.exists()
    assert "baseOption" in text
    assert "echarts.init" in text
    assert REMOTE_SCRIPT_RE.search(text) is None
    assert "echarts-wordcloud" not in text
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_pyecharts_charts.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.charts.pyecharts_charts'`。

- [ ] **Step 3: 实现词云与 Pyecharts 图表**

`webinsight/charts/pyecharts_charts.py`：
```python
"""Offline-rendered word cloud and Pyecharts Timeline charts."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from pyecharts import options as opts
from pyecharts.charts import Bar, Timeline

VENDOR_DIR = Path(__file__).resolve().parent.parent / "assets" / "vendor"
ECHARTS_JS_PATH = VENDOR_DIR / "echarts.min.js"
WORDCLOUD_JS_PATH = VENDOR_DIR / "echarts-wordcloud.min.js"

THEME_STYLES: dict[str, dict[str, Any]] = {
    "LIGHT": {
        "label": "明亮",
        "colors": ["#0F766E", "#D97706", "#2563EB", "#BE123C", "#7C3AED", "#0891B2"],
        "background": "#FFFFFF",
        "text": "#1F2937",
        "axis": "#CBD5E1",
    },
    "DARK": {
        "label": "暗色",
        "colors": ["#5EEAD4", "#FDBA74", "#93C5FD", "#FDA4AF", "#C4B5FD", "#67E8F9"],
        "background": "#0F172A",
        "text": "#E2E8F0",
        "axis": "#334155",
    },
    "MACARONS": {
        "label": "马卡龙",
        "colors": ["#2EC7C9", "#B6A2DE", "#5AB1EF", "#FFB980", "#D87A80", "#8D98B3"],
        "background": "#FFFFFF",
        "text": "#374151",
        "axis": "#E5E7EB",
    },
    "CHALK": {
        "label": "粉笔",
        "colors": ["#F59E0B", "#3B82F6", "#10B981", "#EF4444", "#8B5CF6", "#EC4899"],
        "background": "#FFFDF5",
        "text": "#374151",
        "axis": "#E7E5E4",
    },
}

_REMOTE_SCRIPT_RE = re.compile(
    r'<script[^>]+src=["\'][^"\']*(?:echarts|pyecharts)[^"\']*["\'][^>]*>\s*</script>',
    re.IGNORECASE,
)


def style_for(theme: str) -> dict[str, Any]:
    return THEME_STYLES.get(theme, THEME_STYLES["LIGHT"])


@lru_cache(maxsize=1)
def _vendor_echarts_js() -> str:
    return ECHARTS_JS_PATH.read_text(encoding="utf-8").replace("</script", "<\\/script")


@lru_cache(maxsize=1)
def _vendor_wordcloud_js() -> str:
    return WORDCLOUD_JS_PATH.read_text(encoding="utf-8").replace("</script", "<\\/script")


def _safe_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def build_wordcloud_html(words: list[tuple[str, int]], theme: str = "LIGHT", height: int = 460) -> str:
    items = [(str(word), int(count)) for word, count in words if str(word).strip() and int(count) > 0]
    if not items:
        return '<div style="padding:24px;color:#64748B;font-family:sans-serif;">暂无可展示的词频数据。</div>'

    style = style_for(theme)
    data = [
        {
            "name": word,
            "value": count,
            "textStyle": {"color": style["colors"][index % len(style["colors"])]},
        }
        for index, (word, count) in enumerate(items)
    ]
    option = {
        "backgroundColor": style["background"],
        "tooltip": {"trigger": "item"},
        "toolbox": {
            "right": 12,
            "top": 8,
            "feature": {"saveAsImage": {"pixelRatio": 2, "name": "weblens_wordcloud"}},
        },
        "series": [
            {
                "type": "wordCloud",
                "shape": "circle",
                "left": "center",
                "top": "center",
                "width": "96%",
                "height": "92%",
                "sizeRange": [14, 52],
                "rotationRange": [-30, 30],
                "rotationStep": 15,
                "gridSize": 6,
                "drawOutOfBound": False,
                "textStyle": {
                    "fontFamily": "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, sans-serif",
                    "fontWeight": "bold",
                },
                "emphasis": {"textStyle": {"textShadowBlur": 8, "textShadowColor": style["axis"]}},
                "data": data,
            }
        ],
    }
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; background: {style['background']}; overflow: hidden; }}
  #chart {{ width: 100%; height: {int(height)}px; }}
</style>
</head>
<body>
<div id="chart"></div>
<script>{_vendor_echarts_js()}</script>
<script>{_vendor_wordcloud_js()}</script>
<script>
(function () {{
  var el = document.getElementById('chart');
  if (!window.echarts) {{
    el.innerHTML = '<div style="padding:24px;color:#64748B;font-family:sans-serif;">图表脚本未能初始化。</div>';
    return;
  }}
  var chart = echarts.init(el);
  chart.setOption({_safe_json(option)});
  window.addEventListener('resize', function () {{ chart.resize(); }});
}})();
</script>
</body>
</html>
"""


def build_timeline(timeline_words: dict[str, list[tuple[str, int]]], theme: str = "LIGHT") -> Timeline:
    style = style_for(theme)
    timeline = Timeline(
        init_opts=opts.InitOpts(
            width="100%",
            height="500px",
            bg_color=style["background"],
            page_title="WebLens 动态图表",
        )
    )
    timeline.add_schema(
        play_interval=1500,
        is_auto_play=False,
        is_timeline_show=True,
        is_inverse=False,
        linestyle_opts=opts.LineStyleOpts(color=style["axis"]),
        label_opts=opts.LabelOpts(color=style["text"]),
        checkpointstyle_opts=opts.CheckpointStyleOpts(color=style["colors"][0]),
        controlstyle_opts=opts.ControlStyleOpts(color=style["colors"][0], border_color=style["colors"][0]),
    )
    segments = {label: list(items) for label, items in timeline_words.items() if items}
    if not segments:
        segments = {"全文": [("暂无有效词", 0)]}

    for label, items in segments.items():
        top_items = list(items)[:10]
        words = [word for word, _ in top_items][::-1]
        values = [int(count) for _, count in top_items][::-1]
        bar = (
            Bar()
            .add_xaxis(words)
            .add_yaxis(
                "出现次数",
                values,
                category_gap="45%",
                label_opts=opts.LabelOpts(position="right", color=style["text"]),
            )
            .reversal_axis()
            .set_colors([style["colors"][0]])
            .set_global_opts(
                title_opts=opts.TitleOpts(
                    title=f"{label}高频词",
                    subtitle="Top 10",
                    pos_left="2%",
                    title_textstyle_opts=opts.TextStyleOpts(color=style["text"], font_size=15),
                    subtitle_textstyle_opts=opts.TextStyleOpts(color=style["axis"]),
                ),
                tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow"),
                xaxis_opts=opts.AxisOpts(
                    name="次数",
                    axislabel_opts=opts.LabelOpts(color=style["text"]),
                    name_textstyle_opts=opts.TextStyleOpts(color=style["text"]),
                    splitline_opts=opts.SplitLineOpts(
                        is_show=True,
                        linestyle_opts=opts.LineStyleOpts(color=style["axis"], opacity=0.4),
                    ),
                ),
                yaxis_opts=opts.AxisOpts(
                    axislabel_opts=opts.LabelOpts(color=style["text"]),
                    axisline_opts=opts.AxisLineOpts(
                        linestyle_opts=opts.LineStyleOpts(color=style["axis"])
                    ),
                ),
                legend_opts=opts.LegendOpts(textstyle_opts=opts.TextStyleOpts(color=style["text"])),
                toolbox_opts=opts.ToolboxOpts(
                    is_show=True,
                    feature={
                        "saveAsImage": {
                            "title": "保存为图片",
                            "name": "weblens_timeline",
                            "pixelRatio": 2,
                        }
                    },
                ),
            )
        )
        timeline.add(bar, label)
    return timeline


def _inline_assets_html(option_json: str, theme: str, height: int) -> str:
    style = style_for(theme)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; background: {style['background']}; overflow: hidden; }}
  #chart {{ width: 100%; height: {int(height)}px; }}
</style>
</head>
<body>
<div id="chart"></div>
<script>{_vendor_echarts_js()}</script>
<script>
(function () {{
  var el = document.getElementById('chart');
  if (!window.echarts) {{
    el.innerHTML = '<div style="padding:24px;color:#64748B;font-family:sans-serif;">图表脚本未能初始化。</div>';
    return;
  }}
  var chart = echarts.init(el);
  chart.setOption({option_json});
  window.addEventListener('resize', function () {{ chart.resize(); }});
}})();
</script>
</body>
</html>
"""


def build_timeline_html(timeline: Timeline, theme: str = "LIGHT", height: int = 520) -> str:
    option_json = timeline.dump_options()
    if not isinstance(option_json, str):
        option_json = json.dumps(option_json, ensure_ascii=False)
    return _inline_assets_html(option_json.replace("</", "<\\/"), theme, height)


def export_timeline_html(timeline: Timeline, output_path: Path, theme: str = "LIGHT") -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    timeline.render(str(output_path))
    html = output_path.read_text(encoding="utf-8")
    inline_echarts = f"<script>{_vendor_echarts_js()}</script>"
    html, replaced = _REMOTE_SCRIPT_RE.subn(lambda _match: inline_echarts, html)
    if replaced == 0:
        html = html.replace("</head>", inline_echarts + "</head>", 1)
    style = style_for(theme)
    style_tag = f"<style>html,body{{background:{style['background']};margin:0;}}</style>"
    html = html.replace("</head>", style_tag + "</head>", 1)
    output_path.write_text(html, encoding="utf-8")
    return output_path
```

- [ ] **Step 4: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_pyecharts_charts.py -v`
Expected: PASS。若 Pyecharts 某个 `opts` 参数在安装版本中不存在，根据报错调整为等价配置，但必须保留四个主题、时间轴、内联脚本与 `render()` 导出。

- [ ] **Step 5: 提交**

```bash
git add tests/test_pyecharts_charts.py webinsight/charts/pyecharts_charts.py
git commit -m "feat: 添加离线词云与 Pyecharts 动态时间轴

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 12: 离线样例与端到端分析管线

**Files:**
- Create: `data/samples/article_zh.html`, `data/samples/gbk_page.html`, `data/samples/sources.json`
- Create: `tests/test_pipeline.py`
- Create: `webinsight/pipeline.py`

**Interfaces:**
- Consumes: 全部业务模块（Task 3–11）
- Produces:
  - `DEFAULT_EXAMPLE_URL: str`
  - `list_samples(samples_dir: Path | None = None) -> list[dict[str, str]]`
  - `analyze_html(raw_bytes: bytes, *, source_name: str, base_url: str, options: AnalysisOptions, source_mode: str = "sample", fetch_result: FetchResult | None = None) -> AnalysisResult`
  - `analyze_url(url: str, options: AnalysisOptions) -> AnalysisResult`
  - `analyze_sample(sample_id: str, options: AnalysisOptions, samples_dir: Path | None = None) -> AnalysisResult`

- [ ] **Step 1: 写失败的测试**

`tests/test_pipeline.py`：
```python
import json

import pytest

from webinsight import pipeline
from webinsight.errors import EmptyContentError, FetchError, WebLensError
from webinsight.models import AnalysisOptions, FetchResult
from webinsight.pipeline import (
    DEFAULT_EXAMPLE_URL,
    analyze_html,
    analyze_sample,
    analyze_url,
    list_samples,
)


def test_list_samples_includes_bundled_samples():
    ids = [sample["id"] for sample in list_samples()]
    assert "article_zh" in ids
    assert "gbk_page" in ids


def test_analyze_bundled_article_end_to_end():
    options = AnalysisOptions(top_n=10, min_word_len=2)
    result = analyze_sample("article_zh", options)
    assert result.source_mode == "sample"
    assert result.source_name == "中文文章示例"
    assert result.fetch is None
    assert "城市公园" in result.document.title
    assert result.encoding.lower() in {"utf-8", "utf-8-sig"}
    assert result.stats["char_count"] > 200
    assert result.stats["paragraph_count"] >= 5
    assert not result.word_freq.empty
    assert list(result.timeline_words.keys()) == ["开篇", "中段", "结尾"]
    assert not result.links.empty
    assert not result.images.empty
    assert result.clean_text
    assert result.elapsed_ms >= 0
    assert result.options == options


def test_analyze_bundled_gbk_sample_decodes_without_replacement_char():
    result = analyze_sample("gbk_page", AnalysisOptions())
    assert "gb" in result.encoding.lower()
    assert "�" not in result.document.main_text
    assert "图书馆" in result.document.title
    assert result.encoding_source == "HTML meta"


def test_analyze_sample_unknown_raises_web_lens_error():
    with pytest.raises(WebLensError) as exc_info:
        analyze_sample("missing_sample", AnalysisOptions())
    assert "未找到" in exc_info.value.message


def test_analyze_html_empty_content_raises():
    raw = "<html><body><nav>只有导航</nav><script>var a = 1;</script></body></html>".encode("utf-8")
    with pytest.raises(EmptyContentError):
        analyze_html(raw, source_name="empty", base_url="https://example.com/", options=AnalysisOptions())


def test_analyze_url_uses_fetch_result(monkeypatch):
    html = """<html><head><title>在线页面</title><meta charset="utf-8"></head><body><article>
    <h1>在线页面</h1><p>这是一段足够长的在线页面正文，用于测试在线分析流程。</p>
    <p>第二段正文同样足够长，包含关键词阅读和城市公共空间。</p>
    <p>第三段正文继续补充内容，确保段落统计与词频都有结果。</p>
    </article></body></html>""".encode("utf-8")
    fetched = FetchResult(
        final_url="https://example.com/article",
        status_code=200,
        headers={"content-type": "text/html; charset=utf-8"},
        raw_bytes=html,
        encoding="utf-8",
        encoding_source="响应头",
        elapsed_ms=12,
    )
    monkeypatch.setattr(pipeline, "fetch_html", lambda url: fetched)
    result = analyze_url("https://example.com/article", AnalysisOptions())
    assert result.source_mode == "url"
    assert result.source_name == "https://example.com/article"
    assert result.fetch is fetched
    assert result.document.title == "在线页面"
    assert result.elapsed_ms >= 0


def test_analyze_url_propagates_fetch_error(monkeypatch):
    def fail(_url):
        raise FetchError("目标网站拒绝访问（HTTP 403）", "请更换公开网页")

    monkeypatch.setattr(pipeline, "fetch_html", fail)
    with pytest.raises(FetchError) as exc_info:
        analyze_url("https://example.com/blocked", AnalysisOptions())
    assert "403" in exc_info.value.message


def test_analyze_url_wraps_unexpected_exception(monkeypatch):
    def boom(_url):
        raise RuntimeError("unexpected")

    monkeypatch.setattr(pipeline, "fetch_html", boom)
    with pytest.raises(WebLensError) as exc_info:
        analyze_url("https://example.com/boom", AnalysisOptions())
    assert "意外错误" in exc_info.value.message


@pytest.mark.live
def test_default_example_url_live():
    result = analyze_url(DEFAULT_EXAMPLE_URL, AnalysisOptions())
    assert result.stats["char_count"] > 0
    assert result.document.title
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_pipeline.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.pipeline'`。

- [ ] **Step 3: 创建自建离线样例**

创建 `data/samples/article_zh.html`：
```html
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>城市公园里的慢阅读：让公共空间更有温度</title>
  <meta name="description" content="一篇关于城市公园、社区阅读与公共空间的自建示例文章。">
</head>
<body>
  <nav><a href="/">首页</a><a href="/about">关于</a></nav>
  <article>
    <h1>城市公园里的慢阅读</h1>
    <p>傍晚的社区公园里，一条长长的木椅沿着树荫展开，几位市民带着书本来这里阅读。城市公共空间不只是通行的道路，也可以成为阅读、交流和休息的场所。</p>
    <p>过去一年，社区志愿者在公园里组织了多场阅读活动，参与活动的市民越来越多。有人分享文学，有人推荐科普读物，孩子们则在草地上交换绘本。<a href="/activities/reading-club">查看阅读活动安排</a></p>
    <h2>把公共空间变成阅读客厅</h2>
    <p>设计团队在公园入口设置了一个小型共享书架，市民可以自由取阅，也可以留下自己想分享的书。书架旁还增加了照明和座椅，让夜晚的阅读更加舒适。</p>
    <p>社区工作人员表示，阅读活动会继续与公园管理结合，定期更新书籍，并邀请居民讲述自己的阅读故事。公共空间因此多了一份温度。</p>
    <ul>
      <li>共享书架每天开放，由社区志愿者整理书籍。</li>
      <li>周末阅读活动面向所有市民免费开放。</li>
      <li>参与者可以携带自己的书本来公园交换。</li>
    </ul>
    <blockquote>阅读不需要宏大的场所，一张长椅、一盏灯和一本好书，就能让城市慢下来。</blockquote>
    <h2>让阅读成为社区日常</h2>
    <p>在一次居民座谈中，许多家庭希望公园增加亲子阅读区域，让孩子们在自然环境中接触书本。志愿者团队正在收集意见，计划在下一个季度完善活动方案。</p>
    <p>城市公共空间的温度，来自每一个愿意停留的人。阅读活动让陌生人有了交流的话题，也让社区关系更加紧密。<a href="https://example.org/public-space">了解公共空间案例</a></p>
    <img src="/images/park-reading.jpg" alt="城市公园里的阅读活动">
  </article>
  <footer>WebLens 自建离线样例，仅用于课程演示。</footer>
</body>
</html>
```

创建 `data/samples/sources.json`：
```json
[
  {
    "id": "article_zh",
    "label": "中文文章示例",
    "file": "article_zh.html",
    "base_url": "https://example.com/weblens/park-reading"
  },
  {
    "id": "gbk_page",
    "label": "GBK 编码页面示例",
    "file": "gbk_page.html",
    "base_url": "https://example.com/weblens/gbk-reading"
  }
]
```

用 Python 写入 GBK 样例（避免编辑器保存成 UTF-8）：
```bash
.venv/Scripts/python.exe - <<'PY'
from pathlib import Path
html = """<!doctype html>
<html lang="zh-CN">
<head>
<meta http-equiv="Content-Type" content="text/html; charset=gb2312">
<title>GBK 编码示例：图书馆的午后</title>
</head>
<body>
<article>
<h1>图书馆的午后</h1>
<p>午后的图书馆安静而明亮，靠窗的阅览区坐满了读者。有人在查阅资料，有人在阅读小说，也有人在整理笔记。</p>
<p>这座图书馆收藏了丰富的地方文献，记录了城市多年来的变迁。工作人员定期举办讲座，向市民介绍馆藏资源和检索方法。</p>
<p>对于学生来说，图书馆是学习的重要空间；对于社区居民来说，这里也是了解城市历史的窗口。</p>
</article>
</body>
</html>
"""
Path("data/samples/gbk_page.html").write_bytes(html.encode("gbk"))
PY
```

- [ ] **Step 4: 实现分析管线**

`webinsight/pipeline.py`：
```python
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
```

- [ ] **Step 5: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_pipeline.py -v`
Expected: PASS（`@pytest.mark.live` 的测试默认被跳过）。随后手动运行真实网络测试：
```bash
.venv/Scripts/python.exe -m pytest tests/test_pipeline.py -m live -v
```
若 `DEFAULT_EXAMPLE_URL` 在当前网络不可访问，记录错误并更换一个能通过 `fetch_html` 且包含中文正文的公开静态页面，更新常量与该测试注释。

- [ ] **Step 6: 提交**

```bash
git add data/samples tests/test_pipeline.py webinsight/pipeline.py
git commit -m "feat: 添加离线样例与端到端分析管线

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 13: 导出存储与命令行入口

**Files:**
- Create: `tests/test_storage.py`, `tests/test_cli.py`
- Create: `webinsight/storage.py`, `webinsight/cli.py`

**Interfaces:**
- Consumes: `analyze_sample`, `analyze_url`, 图表函数、`AnalysisResult`
- Produces:
  - `sanitize_name(value: str, default: str = "page") -> str`
  - `dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes`
  - `result_to_dict(result: AnalysisResult) -> dict`
  - `analysis_json_bytes(result: AnalysisResult) -> bytes`
  - `export_filename(result: AnalysisResult, kind: str, ext: str) -> str`
  - `save_run_dir(result: AnalysisResult, output_root: Path) -> Path`
  - `webinsight.cli.main(argv: list[str] | None = None) -> int`

- [ ] **Step 1: 写失败的测试**

`tests/test_storage.py`：
```python
import codecs
import json
from pathlib import Path

from webinsight.models import AnalysisOptions
from webinsight.pipeline import analyze_sample
from webinsight.storage import (
    analysis_json_bytes,
    dataframe_to_csv_bytes,
    export_filename,
    result_to_dict,
    sanitize_name,
    save_run_dir,
)


def test_sanitize_name():
    assert sanitize_name("Example.COM:443") == "Example.COM_443"
    assert sanitize_name("中文 样例", default="sample") == "sample"
    assert len(sanitize_name("a" * 100)) == 50


def test_export_bytes_payload_and_filename():
    result = analyze_sample("article_zh", AnalysisOptions(top_n=10))
    csv_bytes = dataframe_to_csv_bytes(result.word_freq)
    assert csv_bytes.startswith(codecs.BOM_UTF8)

    payload = json.loads(analysis_json_bytes(result).decode("utf-8"))
    assert payload["source_mode"] == "sample"
    assert payload["source_name"] == "中文文章示例"
    assert payload["stats"]["paragraph_count"] >= 5
    assert payload["options"]["custom_stopwords"] == []
    assert payload["word_freq"][0]["词语"]
    assert "word_freq" in payload and "paragraphs" in payload
    assert "raw_html" not in payload
    assert "raw_bytes" not in payload

    assert export_filename(result, "words", "csv") == "weblens_sample_words.csv"
    assert export_filename(result, "clean_text", "txt") == "weblens_sample_clean_text.txt"


def test_result_to_dict_is_json_serializable():
    result = analyze_sample("gbk_page", AnalysisOptions())
    payload = result_to_dict(result)
    json.dumps(payload, ensure_ascii=False)
    assert payload["encoding_source"] == "HTML meta"


def test_save_run_dir_writes_all_local_artifacts(tmp_path):
    result = analyze_sample("article_zh", AnalysisOptions())
    folder = save_run_dir(result, tmp_path)
    expected = ["raw.html", "clean_text.txt", "analysis.json", "words.csv", "paragraphs.csv", "links.csv", "images.csv"]
    for name in expected:
        assert (folder / name).exists(), name
    assert (folder / "raw.html").read_bytes() == result.raw_bytes
    assert (folder / "clean_text.txt").read_text(encoding="utf-8") == result.clean_text
    assert (folder / "words.csv").read_bytes().startswith(codecs.BOM_UTF8)
    data = json.loads((folder / "analysis.json").read_text(encoding="utf-8"))
    assert data["encoding"] == result.encoding

    second = save_run_dir(result, tmp_path)
    assert second != folder
    assert second.exists()
```

`tests/test_cli.py`：
```python
import re

import pytest

from webinsight.cli import main

REMOTE_SCRIPT_RE = re.compile(r'<script[^>]+src=["\']https?://', re.IGNORECASE)


def test_cli_sample_creates_all_outputs(tmp_path, capsys):
    code = main(["--sample", "article_zh", "--out", str(tmp_path), "--top-n", "10", "--theme", "DARK"])
    captured = capsys.readouterr()
    assert code == 0
    assert "分析完成" in captured.out
    run_dirs = [path for path in tmp_path.iterdir() if path.is_dir()]
    assert len(run_dirs) == 1
    folder = run_dirs[0]
    for name in [
        "raw.html", "clean_text.txt", "analysis.json", "words.csv",
        "paragraphs.csv", "links.csv", "images.csv", "pyecharts_timeline.html",
    ]:
        assert (folder / name).exists(), name
    timeline_html = (folder / "pyecharts_timeline.html").read_text(encoding="utf-8")
    assert "baseOption" in timeline_html
    assert REMOTE_SCRIPT_RE.search(timeline_html) is None


def test_cli_unknown_sample_returns_one(tmp_path, capsys):
    code = main(["--sample", "missing_sample", "--out", str(tmp_path)])
    captured = capsys.readouterr()
    assert code == 1
    assert "分析失败" in captured.err
    assert "建议" in captured.err


def test_cli_requires_exactly_one_target(capsys):
    with pytest.raises(SystemExit) as exc_info:
        main([])
    assert exc_info.value.code == 2
    with pytest.raises(SystemExit) as exc_info2:
        main(["https://example.com/", "--sample", "article_zh"])
    assert exc_info2.value.code == 2
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_storage.py tests/test_cli.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.storage'`。

- [ ] **Step 3: 实现存储模块**

`webinsight/storage.py`：
```python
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
```

- [ ] **Step 4: 实现命令行入口**

`webinsight/cli.py`：
```python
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
```

- [ ] **Step 5: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_storage.py tests/test_cli.py -v`
Expected: PASS。

- [ ] **Step 6: 提交**

```bash
git add tests/test_storage.py tests/test_cli.py webinsight/storage.py webinsight/cli.py
git commit -m "feat: 实现结果导出与命令行入口

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 14: 前端视觉方向、应用外壳、侧边栏与页面总览

**Files:**
- Create: `app.py`
- Create: `tests/test_ui_helpers.py`, `tests/test_app_smoke.py`
- Create: `webinsight/ui/__init__.py`, `webinsight/ui/styles.py`, `webinsight/ui/layout.py`, `webinsight/ui/overview.py`

**Interfaces:**
- Consumes: `analyze_url`, `analyze_sample`, `list_samples`, `WebLensError`, `AnalysisResult`, `AnalysisOptions`, `waterfall_option`, `word_bar_option`
- Produces:
  - `inject_styles()`, `metric_cards_html(stats)`, `info_rows_html(rows)`, `result_header_html(...)`, `error_card_html(message, suggestion)`, `landing_html()`
  - `parse_custom_stopwords(raw: str) -> frozenset[str]`
  - `render_sidebar() -> tuple[bool, str, str, str, AnalysisOptions]`
  - `render_error(message, suggestion)`, `render_result(result)`
  - `overview.render(result)`

- [ ] **Step 1: 调用 frontend-design skill 确定视觉方向**

调用 `Skill` 工具加载 `frontend-design`，据此确认本功能页的视觉方案。基线约束（不得违背）：

- 名称 WebLens，副标题“网页内容采集与可视化分析”，口号“把一页网页，读成一张图。”
- 编辑型数据实验室风格：暖纸底色 `#FAF8F3`、墨色 `#14213D`、青绿主色 `#0F766E`、琥珀强调 `#D97706`；标题用衬线字体栈（Georgia / Noto Serif SC），正文用无衬线字体栈。
- 卡片圆角不超过 16px，边框 `#E5E1D8`，克制阴影；避免发光、霓虹、玻璃拟态和模板化渐变。
- 所有从网页抓取的文本必须先 `html.escape` 再进入自定义 HTML；未抓取分析前只展示静态落地页。

- [ ] **Step 2: 写失败的测试**

`tests/test_ui_helpers.py`：
```python
from webinsight.ui.styles import (
    error_card_html,
    info_rows_html,
    landing_html,
    metric_cards_html,
    result_header_html,
)


def test_metric_cards_format_numbers():
    html = metric_cards_html(
        {
            "char_count": 1234,
            "valid_word_count": 56,
            "paragraph_count": 7,
            "link_count": 3,
            "image_count": 2,
            "reading_minutes": 4,
        }
    )
    assert "正文字符" in html
    assert "1,234" in html
    assert "56" in html
    assert "4 分钟" in html
    assert html.count('class="wl-metric"') == 6


def test_dynamic_text_is_escaped():
    header = result_header_html(
        title="<script>alert(1)</script>",
        source_label="来源 & 测试",
        meta='"quoted" <b>bold</b>',
    )
    assert "<script>" not in header
    assert "&lt;script&gt;" in header
    assert "来源 &amp; 测试" in header
    assert "&lt;b&gt;" in header

    rows = info_rows_html([("标题", "<img src=x onerror=alert(1)>"), ("描述", "a & b")])
    assert "<img" not in rows
    assert "&lt;img" in rows
    assert "a &amp; b" in rows

    error = error_card_html("<b>错误</b>", "<script>fix()</script>")
    assert "<b>错误</b>" not in error
    assert "&lt;b&gt;错误&lt;/b&gt;" in error
    assert "<script>fix()</script>" not in error


def test_landing_html_contains_brand_and_three_features():
    html = landing_html()
    assert "WebLens" in html
    assert "把一页网页，读成一张图" in html
    assert html.count('class="wl-feature"') == 3
```

`tests/test_app_smoke.py`：
```python
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_app_initial_render_has_no_exception():
    at = AppTest.from_file(str(APP_PATH), default_timeout=30)
    at.run()
    assert not at.exception
    assert any(button.label == "开始分析" for button in at.button)
    assert any(radio.label == "数据来源" for radio in at.sidebar.radio)
```

- [ ] **Step 3: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_ui_helpers.py tests/test_app_smoke.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'webinsight.ui'`。

- [ ] **Step 4: 实现样式与纯 HTML 组件**

`webinsight/ui/__init__.py`：
```python
"""Streamlit presentation layer for WebLens."""
```

`webinsight/ui/styles.py`：
```python
"""Visual tokens, CSS injection and escaped HTML fragments."""
from __future__ import annotations

import html
from typing import Any, Iterable

import streamlit as st

_CSS = """
<style>
:root {
  --wl-paper: #FAF8F3;
  --wl-ink: #14213D;
  --wl-body: #1F2937;
  --wl-muted: #64748B;
  --wl-line: #E5E1D8;
  --wl-teal: #0F766E;
  --wl-amber: #D97706;
}
.stApp { background: var(--wl-paper); color: var(--wl-body); }
[data-testid="stSidebar"] { background: #F1EFE8; border-right: 1px solid var(--wl-line); }
.block-container { max-width: 1180px; padding-top: 2rem; padding-bottom: 4rem; }
.wl-brand { font-family: Georgia, "Noto Serif SC", "Songti SC", serif; font-size: 1.7rem; font-weight: 700; color: var(--wl-ink); letter-spacing: -0.02em; }
.wl-brand-sub { font-size: 0.8rem; color: var(--wl-muted); margin-bottom: 0.2rem; }
.wl-hero { background: linear-gradient(135deg, #FFFFFF 0%, #F3F8F6 100%); border: 1px solid var(--wl-line); border-radius: 22px; padding: 3rem 2.5rem; box-shadow: 0 18px 50px rgba(20, 33, 61, 0.06); }
.wl-eyebrow { display: inline-block; font-size: 0.72rem; letter-spacing: 0.12em; text-transform: uppercase; color: var(--wl-teal); background: #E6F4F0; border-radius: 999px; padding: 0.3rem 0.7rem; font-weight: 700; }
.wl-hero h1 { font-family: Georgia, "Noto Serif SC", "Songti SC", serif; font-size: clamp(2rem, 4vw, 3.2rem); line-height: 1.15; color: var(--wl-ink); margin: 1rem 0 0.8rem; letter-spacing: -0.02em; }
.wl-lead { font-size: 1.02rem; color: #475569; max-width: 44rem; line-height: 1.8; }
.wl-feature-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 1.6rem; }
.wl-feature { background: rgba(255, 255, 255, 0.72); border: 1px solid var(--wl-line); border-radius: 14px; padding: 16px 18px; }
.wl-feature h3 { font-size: 0.95rem; margin: 0 0 0.35rem; color: var(--wl-ink); }
.wl-feature p { font-size: 0.82rem; color: var(--wl-muted); margin: 0; line-height: 1.6; }
.wl-result-head { margin-bottom: 1.1rem; }
.wl-title { font-family: Georgia, "Noto Serif SC", "Songti SC", serif; font-size: clamp(1.5rem, 2.6vw, 2.2rem); color: var(--wl-ink); margin: 0.55rem 0 0.35rem; line-height: 1.3; }
.wl-result-meta { color: var(--wl-muted); font-size: 0.82rem; line-height: 1.6; word-break: break-all; }
.wl-metric-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 12px; margin: 0.4rem 0 1.2rem; }
.wl-metric { background: #FFFFFF; border: 1px solid var(--wl-line); border-radius: 14px; padding: 14px 16px; box-shadow: 0 4px 16px rgba(20, 33, 61, 0.04); }
.wl-metric-label { font-size: 0.72rem; color: var(--wl-muted); letter-spacing: 0.04em; }
.wl-metric-value { font-size: 1.55rem; font-weight: 750; color: var(--wl-ink); font-variant-numeric: tabular-nums; margin: 0.25rem 0; }
.wl-metric-hint { font-size: 0.68rem; color: #94A3B8; line-height: 1.4; }
.wl-info-card { background: #FFFFFF; border: 1px solid var(--wl-line); border-radius: 14px; padding: 6px 18px; margin: 0.4rem 0 1.2rem; }
.wl-info-row { display: grid; grid-template-columns: 110px 1fr; gap: 12px; padding: 9px 0; border-bottom: 1px solid #F1EFE8; font-size: 0.84rem; }
.wl-info-row:last-child { border-bottom: none; }
.wl-info-key { color: var(--wl-muted); }
.wl-info-val { color: var(--wl-body); word-break: break-word; }
.wl-error-card { background: #FFF7ED; border: 1px solid #FED7AA; border-left: 5px solid var(--wl-amber); border-radius: 14px; padding: 1.2rem 1.4rem; margin: 1rem 0; }
.wl-error-title { font-weight: 700; color: #9A3412; margin-bottom: 0.35rem; }
.wl-error-message { margin: 0.25rem 0; color: #7C2D12; }
.wl-error-suggestion { margin: 0.35rem 0 0; color: #475569; font-size: 0.9rem; }
.wl-footer { text-align: center; color: #94A3B8; font-size: 0.78rem; margin-top: 2.5rem; }
div[data-testid="stTabs"] button { font-weight: 600; }
@media (max-width: 900px) {
  .wl-metric-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .wl-feature-grid { grid-template-columns: 1fr; }
  .wl-hero { padding: 2rem 1.4rem; }
}
@media (max-width: 560px) {
  .wl-metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
"""


def inject_styles() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def metric_cards_html(stats: dict[str, Any]) -> str:
    def fmt(key: str) -> str:
        return f"{int(stats.get(key, 0) or 0):,}"

    cards = [
        ("正文字符", fmt("char_count"), "去空白后的正文长度"),
        ("有效词", fmt("valid_word_count"), "清洗与过滤后词元"),
        ("段落", fmt("paragraph_count"), "识别出的正文块"),
        ("链接", fmt("link_count"), "去重后的页面链接"),
        ("图片", fmt("image_count"), "去重后的图片地址"),
        ("阅读时间", f"{fmt('reading_minutes')} 分钟", "按每分钟 400 字估算"),
    ]
    parts = [
        (
            '<div class="wl-metric">'
            f'<div class="wl-metric-label">{html.escape(label)}</div>'
            f'<div class="wl-metric-value">{html.escape(value)}</div>'
            f'<div class="wl-metric-hint">{html.escape(hint)}</div>'
            "</div>"
        )
        for label, value, hint in cards
    ]
    return '<div class="wl-metric-grid">' + "".join(parts) + "</div>"


def info_rows_html(rows: Iterable[tuple[str, str]]) -> str:
    parts = "".join(
        '<div class="wl-info-row">'
        f'<span class="wl-info-key">{html.escape(str(key))}</span>'
        f'<span class="wl-info-val">{html.escape(str(value))}</span>'
        "</div>"
        for key, value in rows
    )
    return f'<div class="wl-info-card">{parts}</div>'


def result_header_html(*, title: str, source_label: str, meta: str) -> str:
    return (
        '<header class="wl-result-head">'
        f'<div class="wl-eyebrow">{html.escape(source_label)}</div>'
        f'<h1 class="wl-title">{html.escape(title)}</h1>'
        f'<div class="wl-result-meta">{html.escape(meta)}</div>'
        "</header>"
    )


def error_card_html(message: str, suggestion: str = "") -> str:
    suggestion_html = (
        f'<p class="wl-error-suggestion">建议：{html.escape(suggestion)}</p>' if suggestion else ""
    )
    return (
        '<div class="wl-error-card" role="alert">'
        '<div class="wl-error-title">无法完成分析</div>'
        f'<p class="wl-error-message">{html.escape(message)}</p>'
        f"{suggestion_html}"
        "</div>"
    )


def landing_html() -> str:
    return """
<section class="wl-hero">
  <div class="wl-eyebrow">WebLens · 软件系统开发实训</div>
  <h1>把一页网页，读成一张图。</h1>
  <p class="wl-lead">输入一个公开网页地址，WebLens 会完成抓取、编码识别、正文抽取、中文分词与多维可视化，并允许你把清洗文本、结构化数据和动态图表完整导出。</p>
  <div class="wl-feature-grid">
    <div class="wl-feature"><h3>抓取与编码</h3><p>requests 流式抓取、逐跳 URL 安全校验，结合响应头、meta、BOM 与 chardet 自动识别编码。</p></div>
    <div class="wl-feature"><h3>清洗与词频</h3><p>BeautifulSoup 提取正文、段落、链接和图片；正则、停用词与 jieba 分词生成可解释的词频漏斗。</p></div>
    <div class="wl-feature"><h3>多引擎可视化</h3><p>streamlit-echarts、Seaborn、Streamlit 原生图表与 Pyecharts 动态时间轴覆盖课程全部图表要求。</p></div>
  </div>
</section>
"""
```

- [ ] **Step 5: 实现页面总览与布局**

`webinsight/ui/overview.py`：
```python
"""Overview tab: KPI cards, page metadata, cleaning waterfall and top words."""
from __future__ import annotations

import streamlit as st
from streamlit_echarts import st_echarts

from ..charts.echarts_options import waterfall_option, word_bar_option
from ..models import AnalysisResult
from .styles import info_rows_html, metric_cards_html


def render(result: AnalysisResult) -> None:
    st.markdown(metric_cards_html(result.stats), unsafe_allow_html=True)
    source = result.fetch.final_url if result.fetch is not None else result.source_name
    st.markdown(
        info_rows_html(
            [
                ("页面标题", result.document.title),
                ("页面描述", result.document.description or "—"),
                ("来源", source),
                ("HTTP 状态", str(result.fetch.status_code) if result.fetch is not None else "离线样例（不联网）"),
                ("页面语言", result.document.lang or "未声明"),
                ("识别编码", f"{result.encoding}（来源：{result.encoding_source}）"),
                ("分析耗时", f"{result.elapsed_ms} ms"),
                ("警告", f"{len(result.warnings)} 条" if result.warnings else "无"),
            ]
        ),
        unsafe_allow_html=True,
    )

    st.subheader("文本清洗漏斗")
    st.caption("从 jieba 原始词元出发，依次展示停用词、自定义停用词、过短词与纯数字过滤后的词元数量。")
    st_echarts(waterfall_option(result.waterfall), height="360px", key="echarts_waterfall")

    st.subheader("高频词 Top 10")
    top_words = [
        (str(row["词语"]), int(row["次数"]))
        for _, row in result.word_freq.head(10).iterrows()
    ]
    if top_words:
        st_echarts(
            word_bar_option(top_words, int(result.stats["valid_word_count"])),
            height="380px",
            key="echarts_overview_top10",
        )
    else:
        st.info("当前没有有效词，可调整最小词长、停用词开关或自定义停用词后重新分析。")
```

`webinsight/ui/layout.py`（本任务版本；其余标签页在 Task 15/16 接入）：
```python
"""Sidebar, result header, error card and tab orchestration."""
from __future__ import annotations

import re

import streamlit as st

from ..models import AnalysisOptions, AnalysisResult
from ..pipeline import DEFAULT_EXAMPLE_URL, list_samples
from . import overview as overview_tab
from .styles import error_card_html, result_header_html


def parse_custom_stopwords(raw: str) -> frozenset[str]:
    tokens = re.split(r"[\s,，、;；]+", raw or "")
    return frozenset(token.strip().lower() for token in tokens if token.strip())


def render_sidebar() -> tuple[bool, str, str, str, AnalysisOptions]:
    if "url_input" not in st.session_state:
        st.session_state["url_input"] = DEFAULT_EXAMPLE_URL

    with st.sidebar:
        st.markdown(
            '<div class="wl-brand">WebLens</div>'
            '<div class="wl-brand-sub">网页内容采集与可视化分析</div>',
            unsafe_allow_html=True,
        )
        st.caption("把一页网页，读成一张图。")
        mode_label = st.radio("数据来源", ["在线网址", "内置离线样例"], key="source_mode")
        url = ""
        sample_id = ""
        if mode_label == "在线网址":
            url = st.text_input(
                "网页 URL",
                key="url_input",
                placeholder="https://example.com/article",
                help="仅支持公开、无需登录、服务端输出的静态 HTML 页面。",
            )
        else:
            samples = list_samples()
            if samples:
                labels = {item["id"]: item["label"] for item in samples}
                ids = list(labels.keys())
                sample_id = st.selectbox(
                    "选择样例",
                    ids,
                    format_func=lambda value: labels[value],
                    key="sample_select",
                )
                st.caption("离线样例为项目自建内容，用于稳定演示与 GBK 编码测试。")
            else:
                st.warning("未找到内置离线样例。")

        with st.expander("分析参数", expanded=False):
            top_n = st.slider("高频词数量 Top N", min_value=10, max_value=30, value=15, step=1, key="top_n")
            min_word_len = st.slider("最小词长", min_value=1, max_value=3, value=2, step=1, key="min_word_len")
            remove_stopwords = st.toggle("过滤内置停用词", value=True, key="remove_stopwords")
            custom_raw = st.text_area(
                "自定义停用词",
                value="",
                placeholder="用空格或逗号分隔，例如：网页 示例",
                height=84,
                key="custom_stopwords",
            )

        clicked = st.button("开始分析", type="primary", use_container_width=True, key="analyze_button")
        if st.session_state.get("result") is not None:
            st.caption("当前结果可在“动态图表”标签页切换主题并生成独立 HTML。")
        st.divider()
        st.caption("安全边界：仅支持公开 http/https 的 80/443 端口，拦截内网与本机地址；不执行网页脚本。")

    mode = "sample" if mode_label == "内置离线样例" else "url"
    options = AnalysisOptions(
        top_n=top_n,
        min_word_len=min_word_len,
        remove_stopwords=remove_stopwords,
        custom_stopwords=parse_custom_stopwords(custom_raw),
    )
    return clicked, mode, url.strip(), sample_id, options


def render_error(message: str, suggestion: str = "") -> None:
    st.markdown(error_card_html(message, suggestion), unsafe_allow_html=True)


def render_result_header(result: AnalysisResult) -> None:
    source_label = "在线网页" if result.source_mode == "url" else "离线样例"
    mode_label = "在线 URL" if result.source_mode == "url" else "离线样例"
    source_uri = result.fetch.final_url if result.fetch is not None else result.source_name
    meta = (
        f"模式：{mode_label} · 来源：{source_uri} · 编码：{result.encoding}（{result.encoding_source}）"
        f" · 耗时：{result.elapsed_ms} ms · 警告：{len(result.warnings)} 条 · 分析时间：{result.analyzed_at}"
    )
    st.markdown(
        result_header_html(title=result.document.title, source_label=source_label, meta=meta),
        unsafe_allow_html=True,
    )
    for warning in result.warnings:
        st.warning(warning)


def render_result(result: AnalysisResult) -> None:
    render_result_header(result)
    overview_tab.render(result)
```

`app.py`：
```python
"""Streamlit entry point for WebLens."""
from __future__ import annotations

import streamlit as st

from webinsight.errors import WebLensError
from webinsight.pipeline import analyze_sample, analyze_url, list_samples
from webinsight.ui.layout import render_error, render_result, render_sidebar
from webinsight.ui.styles import inject_styles, landing_html


def _run_analysis(mode: str, url: str, sample_id: str, options):
    if mode == "sample":
        return analyze_sample(sample_id, options)
    return analyze_url(url, options)


def main() -> None:
    st.set_page_config(
        page_title="WebLens · 网页内容分析",
        page_icon="🔍",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_styles()
    clicked, mode, url, sample_id, options = render_sidebar()

    if clicked:
        spinner_text = "正在抓取、清洗并生成图表……" if mode == "url" else "正在分析离线样例……"
        with st.spinner(spinner_text):
            try:
                result = _run_analysis(mode, url, sample_id, options)
            except WebLensError as exc:
                st.session_state["result"] = None
                st.session_state["error"] = {"message": exc.message, "suggestion": exc.suggestion}
                st.session_state.pop("timeline_download", None)
            else:
                st.session_state["result"] = result
                st.session_state["error"] = None
                st.session_state.pop("timeline_download", None)

    error = st.session_state.get("error")
    result = st.session_state.get("result")
    if error:
        render_error(error["message"], error.get("suggestion", ""))
        samples = list_samples()
        if mode == "url" and samples:
            st.caption("也可以先用内置离线样例完成完整演示：")
            if st.button("改用离线样例继续演示", key="fallback_sample_button"):
                with st.spinner("正在分析离线样例……"):
                    try:
                        fallback = analyze_sample(samples[0]["id"], options)
                    except WebLensError as exc:
                        st.session_state["error"] = {"message": exc.message, "suggestion": exc.suggestion}
                    else:
                        st.session_state["result"] = fallback
                        st.session_state["error"] = None
                        st.session_state.pop("timeline_download", None)
                        st.rerun()
        return

    if result is not None:
        render_result(result)
    else:
        st.markdown(landing_html(), unsafe_allow_html=True)
        st.markdown(
            '<p class="wl-footer">WebLens · 软件系统开发实训课程项目 · 仅分析公开静态网页</p>',
            unsafe_allow_html=True,
        )


if __name__ == "__main__":
    main()
```

- [ ] **Step 6: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_ui_helpers.py tests/test_app_smoke.py -v`
Expected: PASS。若 AppTest 因 Streamlit 版本 API 差异报错，检查 `at.button`、`at.sidebar.radio` 的实际控件集合后微调断言，不改动应用行为。

- [ ] **Step 7: 提交**

```bash
git add app.py tests/test_ui_helpers.py tests/test_app_smoke.py webinsight/ui
git commit -m "feat: 搭建 Streamlit 外壳、侧边栏与页面总览

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 15: 词频分析、篇章结构、链接与图片标签页

**Files:**
- Create: `tests/test_app_flow.py`
- Create: `webinsight/ui/words.py`, `webinsight/ui/structure.py`, `webinsight/ui/links_images.py`
- Modify: `webinsight/ui/layout.py`（导入新标签页并改为 4 标签布局）

**Interfaces:**
- Consumes: `word_bar_option`, `build_wordcloud_html`, `line_option`, `domain_pie_option`, `build_histogram`, `build_regression`, `build_pairplot`, `dataframe_to_csv_bytes`, `export_filename`
- Produces:
  - `words.render(result: AnalysisResult) -> None`
  - `structure.render(result: AnalysisResult) -> None`
  - `links_images.render(result: AnalysisResult) -> None`
  - `layout.render_result(result)` 渲染页面总览、词频分析、篇章结构、链接与图片 4 个标签页

- [ ] **Step 1: 写失败的集成测试**

`tests/test_app_flow.py`：
```python
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def _click_button(at: AppTest, label: str) -> None:
    button = next(item for item in at.button if item.label == label)
    button.click().run()


def test_offline_sample_flow_renders_analysis_tabs():
    at = AppTest.from_file(str(APP_PATH), default_timeout=90)
    at.run()
    at.sidebar.radio[0].set_value("内置离线样例").run()
    _click_button(at, "开始分析")

    assert not at.exception
    result = at.session_state["result"]
    assert result is not None
    assert result.source_mode == "sample"
    assert result.stats["paragraph_count"] >= 5
    assert any("wl-metric-grid" in item.value for item in at.markdown)
    assert any("wl-title" in item.value for item in at.markdown)
    assert len(at.dataframe) >= 3  # 词频明细、段落指标表、链接明细（图片为空时不计）
```

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_app_flow.py -v`
Expected: FAIL，`len(at.dataframe)` 为 0：Task 14 只渲染了总览，尚未构建词频、篇章结构与链接标签页。

- [ ] **Step 3: 实现三个标签页**

`webinsight/ui/words.py`：
```python
"""Word frequency tab: bar chart, ECharts word cloud, table and text preview."""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components
from streamlit_echarts import st_echarts

from ..charts.echarts_options import word_bar_option
from ..charts.pyecharts_charts import build_wordcloud_html
from ..models import AnalysisResult
from ..storage import dataframe_to_csv_bytes, export_filename


def render(result: AnalysisResult) -> None:
    top_n = result.options.top_n
    words = [
        (str(row["词语"]), int(row["次数"]))
        for _, row in result.word_freq.head(top_n).iterrows()
    ]
    total = int(result.stats["valid_word_count"])

    st.subheader(f"高频词 Top {top_n}")
    if words:
        height = max(360, 26 * len(words) + 90)
        st_echarts(word_bar_option(words, total), height=f"{height}px", key="echarts_words_bar")
    else:
        st.info("没有有效词。可以降低最小词长、关闭内置停用词过滤或减少自定义停用词后重新分析。")

    st.subheader("词云")
    st.caption("ECharts 词云扩展渲染，颜色循环使用当前主题色；可用右上角工具箱保存为图片。")
    if words:
        components.html(build_wordcloud_html(words, theme=result.options.theme), height=480, scrolling=False)
    else:
        st.info("暂无可用于词云的数据。")

    st.subheader("词频明细")
    st.dataframe(result.word_freq, use_container_width=True, hide_index=True)
    st.download_button(
        "下载词频 CSV",
        data=dataframe_to_csv_bytes(result.word_freq),
        file_name=export_filename(result, "words", "csv"),
        mime="text/csv",
        key="download_words_csv",
    )

    st.subheader("清洗后文本预览")
    st.text_area(
        "清洗文本（最多预览 5000 字符，完整文本请下载）",
        value=result.clean_text[:5000] or "（空）",
        height=220,
        disabled=True,
        key=f"clean_text_preview_{result.analyzed_at}",
    )
    st.download_button(
        "下载清洗文本 TXT",
        data=result.clean_text.encode("utf-8"),
        file_name=export_filename(result, "clean_text", "txt"),
        mime="text/plain",
        key="download_clean_text_txt",
    )
```

`webinsight/ui/structure.py`：
```python
"""Structure tab: paragraph trends, Seaborn statistics and native Streamlit line chart."""
from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from streamlit_echarts import st_echarts

from ..charts.echarts_options import line_option
from ..charts.seaborn_charts import build_histogram, build_pairplot, build_regression, setup_chinese_font
from ..models import AnalysisResult
from ..storage import dataframe_to_csv_bytes, export_filename


def render(result: AnalysisResult) -> None:
    frame = result.paragraphs
    if setup_chinese_font() is None:
        st.warning("当前环境未检测到中文字体，Seaborn 图表标签已自动切换为英文，其余图表不受影响。")

    st.subheader("段落长度与有效词数")
    if frame.empty:
        st.info("没有段落指标可供展示。")
    else:
        st_echarts(line_option(frame), height="360px", key="echarts_structure_line")

    st.subheader("累计正文字符数")
    if frame.empty:
        st.info("没有段落指标可供展示。")
    else:
        cumulative = pd.DataFrame(
            {"段落": frame["序号"].tolist(), "累计字符数": frame["字符数"].cumsum().tolist()}
        )
        st.line_chart(cumulative, x="段落", y="累计字符数", height=260)

    st.subheader("段落长度分布")
    hist_fig = build_histogram(frame)
    if hist_fig is not None:
        st.pyplot(hist_fig, use_container_width=True)
        plt.close(hist_fig)
    else:
        st.info("没有足够数据绘制分布图。")

    st.subheader("段落长度与有效词数回归")
    regression = build_regression(frame)
    if regression is not None:
        fig, corr = regression
        st.caption(f"Pearson 相关系数 r = {corr:.3f}；仅表示当前页面段落内的线性相关程度，不代表因果关系；回归与成对关系图共用均匀抽样（最多 60 段）。")
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
    else:
        st.info("有效段落少于 3 个，或变量没有变化，已跳过回归图。")

    st.subheader("段落指标成对关系")
    pair_fig = build_pairplot(frame)
    if pair_fig is not None:
        st.caption("变量：字符数、句子数、平均句长、有效词数；最多均匀抽样 60 个段落。")
        st.pyplot(pair_fig, use_container_width=True)
        plt.close(pair_fig)
    else:
        st.info("有效段落不足或长度分组单一，已跳过成对关系图。")

    st.subheader("段落指标表")
    st.dataframe(frame, use_container_width=True, hide_index=True)
    st.download_button(
        "下载段落指标 CSV",
        data=dataframe_to_csv_bytes(frame),
        file_name=export_filename(result, "paragraphs", "csv"),
        mime="text/csv",
        key="download_paragraphs_csv",
    )
```

`webinsight/ui/links_images.py`：
```python
"""Links and images tab: domain pie chart and detail tables."""
from __future__ import annotations

import streamlit as st
from streamlit_echarts import st_echarts

from ..charts.echarts_options import domain_pie_option
from ..models import AnalysisResult
from ..storage import dataframe_to_csv_bytes, export_filename


def render(result: AnalysisResult) -> None:
    st.subheader("链接域名分布")
    st.caption("按链接域名聚合；超过 6 个域名时其余合并为“其他”。")
    if result.domains.empty:
        st.info("该页面没有提取到可用的 http/https 链接。")
    else:
        st_echarts(domain_pie_option(result.domains), height="380px", key="echarts_domain_pie")

    st.subheader("链接明细")
    if result.links.empty:
        st.info("没有链接记录。")
    else:
        st.dataframe(result.links, use_container_width=True, hide_index=True)
    st.download_button(
        "下载链接 CSV",
        data=dataframe_to_csv_bytes(result.links),
        file_name=export_filename(result, "links", "csv"),
        mime="text/csv",
        key="download_links_csv",
    )

    st.subheader("图片明细")
    if result.images.empty:
        st.info("没有图片记录。")
    else:
        st.dataframe(result.images, use_container_width=True, hide_index=True)
    st.download_button(
        "下载图片 CSV",
        data=dataframe_to_csv_bytes(result.images),
        file_name=export_filename(result, "images", "csv"),
        mime="text/csv",
        key="download_images_csv",
    )
```

- [ ] **Step 4: 接入布局**

修改 `webinsight/ui/layout.py`：在 `from . import overview as overview_tab` 附近加入
```python
from . import links_images as links_tab
from . import structure as structure_tab
from . import words as words_tab
```
并把 `render_result` 替换为：
```python
def render_result(result: AnalysisResult) -> None:
    render_result_header(result)
    tab_overview, tab_words, tab_structure, tab_links = st.tabs(
        ["页面总览", "词频分析", "篇章结构", "链接与图片"]
    )
    with tab_overview:
        overview_tab.render(result)
    with tab_words:
        words_tab.render(result)
    with tab_structure:
        structure_tab.render(result)
    with tab_links:
        links_tab.render(result)
```

- [ ] **Step 5: 运行测试确认通过**

Run: `.venv/Scripts/python.exe -m pytest tests/test_app_flow.py tests/test_app_smoke.py -v`
Expected: PASS。若 AppTest 的不支持信息明确指向第三方自定义组件（`streamlit_echarts` 或 `components.html`），按以下方式在测试中用 monkeypatch 替换渲染调用，继续真实执行 `analyze_sample`、数据表与 HTML 头部，不得删除该测试：
```python
from unittest.mock import patch

def test_offline_sample_flow_renders_analysis_tabs():
    with patch("webinsight.ui.overview.st_echarts", lambda *a, **k: None), \
         patch("webinsight.ui.words.st_echarts", lambda *a, **k: None), \
         patch("webinsight.ui.words.components.html", lambda *a, **k: None), \
         patch("webinsight.ui.structure.st_echarts", lambda *a, **k: None), \
         patch("webinsight.ui.links_images.st_echarts", lambda *a, **k: None):
        at = AppTest.from_file(str(APP_PATH), default_timeout=90)
        at.run()
        at.sidebar.radio[0].set_value("内置离线样例").run()
        _click_button(at, "开始分析")
        assert not at.exception
        result = at.session_state["result"]
        assert result is not None
        assert result.source_mode == "sample"
        assert any("wl-metric-grid" in item.value for item in at.markdown)
```
仅当原始版本确认因 AppTest 组件限制失败时采用该替代写法；Seaborn 图表不要 mock。

- [ ] **Step 6: 提交**

```bash
git add tests/test_app_flow.py webinsight/ui/words.py webinsight/ui/structure.py webinsight/ui/links_images.py webinsight/ui/layout.py
git commit -m "feat: 实现词频、篇章结构、链接与图片标签页

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 16: 动态图表、数据导出、完整集成与本地端到端验证

**Files:**
- Create: `webinsight/ui/dynamic.py`, `webinsight/ui/exports.py`, `README.md`
- Modify: `webinsight/ui/layout.py`（接入全部 6 个标签页）
- Modify: `tests/test_app_flow.py`（补错误路径与离线回退测试）

**Interfaces:**
- Consumes: `THEME_STYLES`, `build_timeline`, `build_timeline_html`, `export_timeline_html`, `analysis_json_bytes`, `dataframe_to_csv_bytes`, `export_filename`
- Produces:
  - `dynamic.render(result: AnalysisResult) -> None`
  - `exports.render(result: AnalysisResult) -> None`
  - `layout.render_result(result)` 渲染 6 个标签页
  - 6 标签页的本地可运行 Streamlit 应用与 README 本地运行说明

- [ ] **Step 1: 先补失败的测试**

在 `tests/test_app_flow.py` 末尾添加：
```python
def test_invalid_url_shows_error_and_offline_fallback():
    at = AppTest.from_file(str(APP_PATH), default_timeout=90)
    at.run()
    at.sidebar.text_input[0].set_value("ftp://example.com/file").run()
    _click_button(at, "开始分析")

    assert not at.exception
    assert at.session_state["result"] is None
    assert at.session_state["error"] is not None
    assert any("wl-error-card" in item.value for item in at.markdown)

    _click_button(at, "改用离线样例继续演示")
    assert not at.exception
    assert at.session_state["result"] is not None
    assert at.session_state["result"].source_mode == "sample"
```

并在 Task 15 的离线流程测试中追加对动态图表与导出标签页的断言：
```python
    assert any(button.label == "生成可离线打开的独立 HTML" for button in at.button)
    assert any(area.label.startswith("清洗后正文") for area in at.text_area)
```
若 AppTest 版本未收集标签页内的 `st.button` 或 `st.text_area`，改为断言 6 个标签文案均出现在 `at` 元素树中（例如遍历 `at.get("tab")` 或序列化元素列表），不得仅删除断言而不检查新增标签页。

- [ ] **Step 2: 运行测试确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_app_flow.py -v`
Expected: FAIL：现有 4 标签版本中不存在“生成可离线打开的独立 HTML”按钮，也没有标签以“清洗后正文”开头的导出文本区；非法 URL 回退路径在 Task 14 已实现，其用例应通过。

- [ ] **Step 3: 实现动态图表与导出标签页**

`webinsight/ui/dynamic.py`：
```python
"""Dynamic tab: Pyecharts Timeline with selectable theme and standalone HTML export."""
from __future__ import annotations

import tempfile
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from ..charts.pyecharts_charts import THEME_STYLES, build_timeline, build_timeline_html, export_timeline_html
from ..models import AnalysisResult, VALID_THEMES
from ..storage import export_filename

_THEME_ORDER = [key for key in VALID_THEMES if key in THEME_STYLES]


def render(result: AnalysisResult) -> None:
    st.subheader("开篇 / 中段 / 结尾高频词时间轴")
    st.caption("使用 Pyecharts Timeline 构建；切换主题后点击播放或拖动时间轴查看不同段落区段的高频词。")

    default_theme = result.options.theme if result.options.theme in _THEME_ORDER else _THEME_ORDER[0]
    theme = st.selectbox(
        "图表主题",
        _THEME_ORDER,
        index=_THEME_ORDER.index(default_theme),
        format_func=lambda key: f"{THEME_STYLES[key]['label']}（{key}）",
        key="dynamic_theme",
    )

    segments = result.timeline_words or {}
    if not any(segments.values()):
        st.info("没有有效词，暂时无法生成动态图表。")
        return

    timeline = build_timeline(segments, theme=theme)
    components.html(build_timeline_html(timeline, theme=theme), height=560, scrolling=False)

    digest = f"{result.analyzed_at}:{theme}"
    if st.button("生成可离线打开的独立 HTML", key="generate_timeline_html"):
        with tempfile.TemporaryDirectory() as temp_dir:
            exported = export_timeline_html(timeline, Path(temp_dir) / "timeline.html", theme=theme)
            st.session_state["timeline_download"] = {
                "key": digest,
                "data": exported.read_bytes(),
                "file_name": export_filename(result, "timeline", "html"),
            }

    download = st.session_state.get("timeline_download")
    if download and download.get("key") == digest:
        st.download_button(
            "下载 Pyecharts 独立 HTML",
            data=download["data"],
            file_name=download["file_name"],
            mime="text/html",
            key="download_timeline_html",
        )
        st.caption("下载文件已内联 ECharts 脚本，可离线双击打开，并支持拖动时间轴与切换三段数据。")
```

`webinsight/ui/exports.py`：
```python
"""Exports tab: analysis summary and all downloadable artifacts."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from ..models import AnalysisResult
from ..storage import analysis_json_bytes, dataframe_to_csv_bytes, export_filename


def render(result: AnalysisResult) -> None:
    st.subheader("分析摘要")
    source = result.fetch.final_url if result.fetch is not None else result.source_name
    summary = pd.DataFrame(
        [
            ("页面标题", result.document.title),
            ("数据来源", source),
            ("分析模式", "在线 URL" if result.source_mode == "url" else "离线样例"),
            ("识别编码", f"{result.encoding}（{result.encoding_source}）"),
            ("分析时间", result.analyzed_at),
            ("分析耗时", f"{result.elapsed_ms} ms"),
            ("高频词选项", f"Top {result.options.top_n}，最小词长 {result.options.min_word_len}，内置停用词：{'开' if result.options.remove_stopwords else '关'}"),
        ],
        columns=["字段", "值"],
    )
    st.dataframe(summary, use_container_width=True, hide_index=True)

    st.subheader("清洗后正文")
    st.text_area(
        "清洗后正文（最多预览 5000 字符）",
        value=result.clean_text[:5000] or "（空）",
        height=220,
        disabled=True,
        key=f"clean_text_full_{result.analyzed_at}",
    )

    st.subheader("下载全部结果")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.download_button(
            "完整分析 JSON",
            data=analysis_json_bytes(result),
            file_name=export_filename(result, "analysis", "json"),
            mime="application/json",
            key="download_analysis_json",
            use_container_width=True,
        )
        st.download_button(
            "清洗文本 TXT",
            data=result.clean_text.encode("utf-8"),
            file_name=export_filename(result, "clean_text", "txt"),
            mime="text/plain",
            key="download_clean_text_full",
            use_container_width=True,
        )
        st.download_button(
            "原始 HTML",
            data=result.raw_bytes,
            file_name=export_filename(result, "raw", "html"),
            mime="text/html",
            key="download_raw_html",
            use_container_width=True,
        )
    with col2:
        st.download_button(
            "词频 CSV",
            data=dataframe_to_csv_bytes(result.word_freq),
            file_name=export_filename(result, "words", "csv"),
            mime="text/csv",
            key="download_words_full",
            use_container_width=True,
        )
        st.download_button(
            "段落指标 CSV",
            data=dataframe_to_csv_bytes(result.paragraphs),
            file_name=export_filename(result, "paragraphs", "csv"),
            mime="text/csv",
            key="download_paragraphs_full",
            use_container_width=True,
        )
    with col3:
        st.download_button(
            "链接 CSV",
            data=dataframe_to_csv_bytes(result.links),
            file_name=export_filename(result, "links", "csv"),
            mime="text/csv",
            key="download_links_full",
            use_container_width=True,
        )
        st.download_button(
            "图片 CSV",
            data=dataframe_to_csv_bytes(result.images),
            file_name=export_filename(result, "images", "csv"),
            mime="text/csv",
            key="download_images_full",
            use_container_width=True,
        )
    st.caption("CSV 使用 UTF-8 with BOM 编码，便于 Excel 直接打开中文；独立动态图表请在“动态图表”标签页生成并下载。")
```

- [ ] **Step 4: 接入完整 6 标签布局**

修改 `webinsight/ui/layout.py`：新增导入
```python
from . import dynamic as dynamic_tab
from . import exports as exports_tab
```
并把 `render_result` 替换为：
```python
def render_result(result: AnalysisResult) -> None:
    render_result_header(result)
    tabs = st.tabs(["页面总览", "词频分析", "篇章结构", "链接与图片", "动态图表", "数据与导出"])
    with tabs[0]:
        overview_tab.render(result)
    with tabs[1]:
        words_tab.render(result)
    with tabs[2]:
        structure_tab.render(result)
    with tabs[3]:
        links_tab.render(result)
    with tabs[4]:
        dynamic_tab.render(result)
    with tabs[5]:
        exports_tab.render(result)
```

- [ ] **Step 5: 运行全量单元与集成测试**

Run: `.venv/Scripts/python.exe -m pytest -v`
Expected: 全部非 live 测试 PASS，live 测试 skipped。若 AppTest 对 `streamlit-echarts` 或 `components.html` 的限制导致失败，按 Task 15 的 monkeypatch 说明仅替换第三方渲染调用；`pyecharts` 的 `build_timeline`、`export_timeline_html` 继续由单元测试真实覆盖。

- [ ] **Step 6: 编写 README（本地运行说明，在线地址在 Task 17 补充）**

创建 `README.md`：
````markdown
# WebLens · 网页内容采集与可视化分析平台

WebLens 是一个基于 Streamlit 的单页网页分析应用：输入公开静态网页 URL（或选择内置离线样例），自动完成安全校验、流式抓取、编码识别、BeautifulSoup 正文解析、正则清洗、jieba 分词、词频统计与多维可视化，并支持导出原始 HTML、清洗文本、CSV、JSON 与独立 Pyecharts HTML。

## 功能一览

- 页面总览：正文/词元/段落/链接/图片/阅读时长 KPI，文本清洗漏斗（ECharts 瀑布图），高频词 Top 10。
- 词频分析：水平柱状图、ECharts 词云、词频明细表、清洗文本预览与下载。
- 篇章结构：段落长度双折线图、累计字符数 `st.line_chart`、Seaborn 直方图/回归图/成对关系图、段落指标表。
- 链接与图片：链接域名环形饼图、链接与图片明细表、CSV 导出。
- 动态图表：Pyecharts Timeline 展示开篇/中段/结尾高频词，支持 4 套主题（LIGHT/DARK/MACARONS/CHALK）与独立 HTML 导出。
- 数据与导出：完整分析 JSON、清洗文本、原始 HTML、词频/段落/链接/图片 CSV。
- 命令行：`python -m webinsight.cli <url>` 或 `--sample article_zh`，输出与网页端一致的本地文件。

## 目录结构

```text
app.py                    # Streamlit 入口
webinsight/               # 核心包
  url_safety.py           # URL 语法与 SSRF 防护
  fetcher.py              # 请求、重定向、编码检测与解码
  parser.py               # BeautifulSoup 正文/段落/链接/图片抽取
  cleaner.py              # 文本清洗、停用词、jieba 分词与词频漏斗
  metrics.py              # 指标、段落、域名与时间线切片
  pipeline.py             # URL/样例分析管线
  storage.py              # JSON/CSV/TXT/HTML 序列化与落盘
  cli.py                  # 命令行入口
  charts/                 # ECharts/Seaborn/Pyecharts 与词云构建
  ui/                     # Streamlit 侧边栏、标签页与样式
  assets/vendor/          # 内联的 ECharts 与 echarts-wordcloud 脚本
data/samples/             # 自建 UTF-8 / GBK 离线样例
data/stopwords_zh.txt     # 内置中文停用词表
scripts/                  # 资源获取、图表与幻灯片脚本
tests/                    # pytest 测试
docs/                     # 设计文档、报告、答辩材料与截图
```

## 本地运行

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
.venv\Scripts\python.exe -m streamlit run app.py
```

浏览器打开 `http://localhost:8501`。仓库已提交 `webinsight/assets/vendor/` 静态脚本，无需首次下载；如需重新获取，可运行 `.venv/Scripts/python.exe scripts/fetch_vendor_assets.py`。

## 命令行使用

```bash
.venv\Scripts\python.exe -m webinsight.cli --sample article_zh --out data/runs
.venv\Scripts\python.exe -m webinsight.cli https://docs.python.org/zh-cn/3/tutorial/introduction.html --top-n 15 --theme DARK
```

## 测试

```bash
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m pytest -m live -v
```

默认测试不访问外网，全部使用自建样例和伪造 session/resolver；`live` 标记的测试会访问真实公开网页，用于验证端到端网络链路。

## 安全边界与已知限制

- 仅允许 http/https、80/443 端口、无凭据 URL；解析全部 DNS 地址并拦截回环、私网、链路本地、组播、保留与未指定地址；重定向逐跳校验，最多 3 跳。
- 仅支持服务端输出的静态 HTML；不执行 JavaScript、不登录、不提交表单，不分析依赖前端渲染、登录墙或付费墙的页面。
- 单页即时分析，不跨页爬取、不持久化用户数据；应用运行在内存中，不保存历史记录。
- 抓取上限 3 MiB，超时 (5s, 15s)，仅对连接错误与 5xx 重试一次；不绕过验证码或反爬机制。
````

- [ ] **Step 7: 本地启动与浏览器端到端验证**

1. 在后台启动：
   ```bash
   .venv/Scripts/python.exe -m streamlit run app.py --server.headless true --server.port 8501
   ```
   轮询 `curl -s http://localhost:8501/_stcore/health`，直到返回 `ok`；查看日志确认无启动异常。
2. 调用 `browser-use` skill，严格遵循其“本机专用配置”（专用 Chrome 配置与 CDP 地址），打开 `http://localhost:8501`：
   - 落地页截图保存为 `docs/screenshots/local_landing.png`。
   - 选择“内置离线样例” → 点击“开始分析”，确认无异常；依次截图 6 个标签页：`local_overview.png`、`local_words.png`、`local_structure.png`、`local_links.png`、`local_dynamic.png`、`local_exports.png`。确认瀑布图、词云、Seaborn 三图、Timeline 均可见。
   - 在动态图表标签切换 2 个主题（如 DARK、MACARONS），确认图表重绘；点击“生成可离线打开的独立 HTML”，下载并打开验证时间轴可拖动、无外网脚本请求（可用浏览器 DevTools Network 或离线断网验证）。
   - 在数据与导出/各标签页各下载至少 1 个文件，确认非空且中文正常（CSV 带 BOM）。
   - 切换回“在线网址”，使用默认 Python 官方教程 URL 分析一次，确认 6 个标签页均正常，截图 `local_live_overview.png`；若默认 URL 在当前网络不可达，按 Task 12 的规则更换可用公开 URL 并记录。
   - 输入 `http://127.0.0.1:8501/` 或 `ftp://example.com`，确认显示友好错误卡片与“改用离线样例继续演示”按钮；点击回退样例成功。
   - 用窄视口（约 390×844）检查落地页与总览卡片布局无横向溢出，截图 `local_mobile_overview.png`。
3. 验证结束后停止本地 Streamlit 进程，保存一张或两张关键截图到 `docs/screenshots/`，其余截图同样纳入仓库供报告使用（单张控制在 500 KB 内；若过大用 PNG 压缩工具处理，不改变内容）。

- [ ] **Step 8: 提交**

```bash
git add README.md webinsight/ui/dynamic.py webinsight/ui/exports.py webinsight/ui/layout.py tests/test_app_flow.py docs/screenshots
git commit -m "feat: 完成动态图表、数据导出与本地端到端验证

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

### Task 17: GitHub 公开仓库与 Streamlit Cloud 公网部署

**Files:**
- Create: `docs/deployment-notes.md`
- Create: `docs/evidence/cloud-health.txt`（部署后写入，供 Task 18 的报告与幻灯片引用）
- Create: `docs/screenshots/cloud_*.png`
- Modify: `README.md`（新增“在线体验”章节）
- Verify: `.gitignore` 覆盖敏感与临时文件

**Interfaces:**
- Consumes: 已提交的本地应用、`requirements.txt`、`packages.txt`、`docs/screenshots/` 中本地验证截图
- Produces:
  - 公开 GitHub 仓库 URL（默认名称 `weblens-web-analyzer`）
  - 公开 Streamlit Cloud 应用 URL（`https://*.streamlit.app`）
  - `docs/evidence/cloud-health.txt`，格式至少包含 `app_url=...`、`repo_url=...`、`checked_at_utc=...`、`health=...`、`http_code=...`、`result=pass`
  - `docs/deployment-notes.md` 与云端截图

**安全与操作约束：**
- 只创建**公开**仓库，不写入任何 token、cookie、密码、浏览器配置或私密文件；不要把 `.streamlit/secrets.toml`、`.env`、`.venv/` 或 `data/runs/` 提交进仓库。
- GitHub / Streamlit Cloud 登录若需验证码、邮箱验证、二次验证或授权确认，由用户在已打开的谷歌浏览器中完成；助手不读取、不导出、不猜测浏览器 Cookie 或密码。
- 若操作过程中 `gh auth login --web` 需要一次性验证码，提示用户在浏览器输入；等待用户明确回复完成后再继续。

- [ ] **Step 1: 部署前一致性检查**

Run:
```bash
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m compileall -q app.py webinsight scripts
.venv/Scripts/python.exe -c "from webinsight.pipeline import DEFAULT_EXAMPLE_URL; print(DEFAULT_EXAMPLE_URL)"
```
Expected: 测试全部 PASS（live skipped），compileall 无错误。

检查敏感文件与忽略规则：
```bash
cat .gitignore
git ls-files | grep -Ei '(^|/)(\.env|secrets\.toml|.*\.pem|.*\.key)$' || true
git status --short
```
Expected: `.gitignore` 至少包含 `.venv/`、`.streamlit/secrets.toml`、`.env`、`data/runs/`、`.local/`、`__pycache__/`、`.pytest_cache/`；敏感文件扫描无输出；除尚未提交的 Task 16 变更外无意外文件。若 `.gitignore` 缺少上述任意项，先补齐并提交。

- [ ] **Step 2: 完成 GitHub 登录并创建公开仓库**

1. 检查登录：
   ```bash
   gh auth status
   ```
   若未登录，执行：
   ```bash
   gh auth login --hostname github.com --git-protocol https --web
   ```
   按提示在浏览器完成授权（如需验证码/2FA，等待用户完成）。再次运行 `gh auth status` 确认已登录。
2. 确认本地仓库与分支：
   ```bash
   git status --short
   git branch --show-current
   git remote -v
   ```
   Expected: 当前分支 `main`；工作区干净（否则先提交）；如尚无 `origin` 则继续，如已有 `origin` 确认它指向本次要创建的仓库。
3. 选择不冲突的仓库名并创建：
   ```bash
   OWNER=$(gh api user --jq .login)
   REPO_NAME="weblens-web-analyzer"
   if gh repo view "$OWNER/$REPO_NAME" >/dev/null 2>&1; then REPO_NAME="weblens-web-analyzer-app"; fi
   if gh repo view "$OWNER/$REPO_NAME" >/dev/null 2>&1; then REPO_NAME="weblens-web-analyzer-2026"; fi
   echo "$OWNER/$REPO_NAME"
   ```
   若第二个候选仍冲突，继续加数字后缀直到不存在；绝不覆盖已有仓库。
   若 `origin` 不存在：
   ```bash
   gh repo create "$REPO_NAME" --public --source=. --remote=origin --push --description "WebLens 网页内容采集与可视化分析平台（Streamlit）"
   ```
   若 `origin` 已存在：`git push -u origin main`。
4. 验证公开性与远端提交：
   ```bash
   gh repo view "$OWNER/$REPO_NAME" --json url,visibility,defaultBranchRef
   git ls-remote --heads origin main
   ```
   Expected: `visibility` 为 `PUBLIC`，远端 `main` 的 SHA 与本地 `git rev-parse HEAD` 一致。记录 `REPO_URL`。

- [ ] **Step 3: 在 Streamlit Cloud 部署应用**

1. 调用 `browser-use` skill 并严格遵循其“本机专用配置”（专用 Chrome 配置 + CDP 地址）。优先复用用户已登录 GitHub 与 Streamlit Cloud 的浏览器状态；如果自动化使用的配置未登录，如实在浏览器中打开登录页，请用户在页面完成登录/授权（验证码、2FA 由用户完成）。
2. 打开 `https://share.streamlit.io/`，确认已登录后点击 “Create app” / “New app” → “Deploy a public app from GitHub”。
3. 填写部署表单：
   - Repository：`$OWNER/$REPO_NAME`
   - Branch：`main`
   - Main file path：`app.py`
   - App URL（如界面要求自定义子域名）：优先 `weblens-web-analyzer`，被占用则 `weblens-web-analyzer-<随机数>`。
4. 点击 “Deploy”，等待构建与启动。构建期间观察页面安装日志，直到出现可访问的应用界面或明确的失败日志。将部署时间、页面提示、实际构建耗时记录到 `docs/deployment-notes.md`。
5. 如果构建失败：
   - 读取真实错误日志，按 `superpowers:systematic-debugging` 定位根因（常见：缺少系统字体、依赖版本、未提交 vendor 脚本、导入路径、Python 版本不兼容）。
   - 修复后本地跑全部测试 → 提交 → `git push origin main` → 等待 Streamlit Cloud 自动重新部署。
   - 每次失败与修复都记录到 `docs/deployment-notes.md`（现象、根因、修复提交、复测结果），不得只写“已修复”。
6. 部署成功后，从浏览器地址栏或页面分享入口复制公开应用 URL（`https://...streamlit.app`）。

- [ ] **Step 4: 云端浏览器端到端验收**

1. 用浏览器打开公开应用 URL，等待冷启动完成，执行与 Task 16 相同的验收路径：
   - 落地页正常、无需登录即可访问；截图 `docs/screenshots/cloud_landing.png`。
   - 选择“内置离线样例” → 分析成功；确认 6 个标签页、瀑布图、词云、Seaborn 三图、Timeline 全部渲染。截图 `cloud_overview.png`、`cloud_words.png`、`cloud_structure.png`、`cloud_links.png`、`cloud_dynamic.png`、`cloud_exports.png`。
   - 切换 Pyecharts 主题 2 次、生成并下载独立 HTML，验证离线打开可交互；下载 JSON、TXT、CSV 各至少 1 个并检查内容非空、中文正常。
   - 使用默认公开 URL（或 Task 16 已验证可用的替代公开 URL）完成在线分析，截图 `cloud_live_overview.png`；确认网络抓取在 Streamlit Cloud 服务端工作。
   - 输入 `http://127.0.0.1/`、`http://192.168.1.1/` 或 `ftp://example.com`，确认出现友好的中文错误提示，且“改用离线样例继续演示”可恢复分析。
   - 窄视口（约 390×844）检查无横向溢出，截图 `cloud_mobile_overview.png`。
2. 若任一验收失败：停止验收，记录现象与日志，定位并修复，提交推送，等待云重新部署后从第 1 步完整重测。
3. 截图文件控制在单张 500 KB 内，命名与上表一致；不要提交对页面内容的伪造或编辑。

- [ ] **Step 5: 用命令行核验公开访问并写入证据文件**

在 Git Bash 中把 `APP_URL`、`REPO_URL` 替换为真实值后执行：
```bash
APP_URL="https://<实际子域名>.streamlit.app"
REPO_URL="https://github.com/<owner>/<repo>"
mkdir -p docs/evidence
HTTP_CODE=$(curl -sS -o /dev/null -w "%{http_code}" --max-time 90 "$APP_URL")
HEALTH=$(curl -sS --max-time 90 "$APP_URL/_stcore/health")
{
  echo "checked_at_utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "app_url=$APP_URL"
  echo "repo_url=$REPO_URL"
  echo "health=$HEALTH"
  echo "http_code=$HTTP_CODE"
  echo "commit=$(git rev-parse HEAD)"
  echo "result=pass"
} | tee docs/evidence/cloud-health.txt
```
Expected: `http_code` 为 200 或 303（Streamlit 入口可访问），`health` 为 `ok`，`result=pass`。若冷启动超时，等待 60 秒重试，最多 5 次；仍失败则记录真实输出并排查，不得伪造 `result=pass`。如果命令行网络受限但浏览器能打开，记录浏览器实际结果与命令行错误，并在 `deployment-notes.md` 说明。

同时确认仓库公开可匿名访问：
```bash
curl -sS -o /dev/null -w "%{http_code}\n" --max-time 30 "$REPO_URL"
```
Expected: `200`。

- [ ] **Step 6: 写入部署记录并更新 README**

创建 `docs/deployment-notes.md`，包含以下小节并填写真实内容：
```markdown
# WebLens 部署记录

## 交付链接
- 公开仓库：<REPO_URL>
- 公开应用：<APP_URL>
- 部署日期（UTC）：<实际日期时间>
- 部署提交：<完整 commit SHA>

## Streamlit Cloud 配置
- Repository：<owner/repo>
- Branch：main
- Main file path：app.py
- Python / 系统依赖：requirements.txt、packages.txt（fonts-noto-cjk）
- Secrets：未使用

## 部署过程与问题
- 初次部署结果：<成功/失败，构建耗时>
- 问题与修复：<按时间顺序记录每次失败日志摘要、根因、修复提交、重测结果；若无失败写明“无”>
- 本地验证：<指向 docs/evidence 与截图>

## 云端验收清单
- [x] 落地页匿名可访问
- [x] 离线样例 6 个标签页与全部图表正常
- [x] 在线公开 URL 分析成功（记录 URL）
- [x] 主题切换、时间轴 HTML、CSV/JSON/TXT 下载正常
- [x] 非法 URL / 内网地址被友好拦截并支持离线回退
- [x] 移动端窄视口无横向溢出
- 命令行健康检查：<结果>
```
将方括号占位内容替换为实际值（部署后不得保留尖括号占位）。在 `README.md` 顶部“WebLens · 网页内容采集与可视化分析平台”介绍后新增：

````markdown
## 在线体验

- 公开应用：<APP_URL>
- 源码仓库：<REPO_URL>

应用部署在 Streamlit Community Cloud，无需登录即可使用；首次打开可能需要等待冷启动。若外部网络暂时不可用，可选择“内置离线样例”完成完整演示。

![WebLens 页面总览](docs/screenshots/cloud_overview.png)
````

同时把 README 中的 `<APP_URL>` 与 `<REPO_URL>` 替换为真实链接；提交前检查 `README.md` 与 `docs/deployment-notes.md` 均不残留任何尖括号占位。

- [ ] **Step 7: 提交并确认持续部署**

```bash
git add README.md docs/deployment-notes.md docs/evidence/cloud-health.txt docs/screenshots
git commit -m "docs: 记录 GitHub 与 Streamlit Cloud 部署结果

Co-Authored-By: Claude Code <noreply@anthropic.com>"
git push origin main
```
推送后等待 Streamlit Cloud 自动重建（通常 1–4 分钟），用浏览器刷新公开应用并复测落地页与离线样例；再运行一次 `curl -sS "$APP_URL/_stcore/health"` 确认仍为 `ok`。若重建失败，读取云端日志修复后再次提交推送，直至成功。

- [ ] **Step 8: 验证最终状态**

Run:
```bash
git status --short
git log --oneline -5
gh repo view --json url,visibility,defaultBranchRef
curl -sS "$APP_URL/_stcore/health"
```
Expected: 工作区干净、最近提交包含部署记录、仓库 `PUBLIC`、远端 `main` 已推送、云端健康检查 `ok`。

---

### Task 18: 证据归档、架构图、课程设计报告、答辩 PPT、讲稿与最终验收

**Files:**
- Create: `docs/evidence/pytest.txt`, `docs/evidence/live-test.txt`, `docs/evidence/cli-sample.txt`, `docs/evidence/cli-live.txt`, `docs/evidence/sample_analysis.json`, `docs/evidence/live_analysis.json`
- Create: `scripts/build_diagrams.py`, `docs/diagrams/architecture.png`, `docs/diagrams/data_flow.png`
- Create: `docs/课程设计报告.docx`（通过 `docx` skill 生成）
- Create: `scripts/build_slides.py`, `docs/终期答辩.pptx`
- Create: `docs/答辩讲稿.md`
- Modify: `README.md`（追加“文档与答辩材料”链接）

**Interfaces:**
- Consumes: 全部测试与部署产物、`docs/screenshots/`、`docs/evidence/cloud-health.txt`、`docs/deployment-notes.md`、`AnalysisResult`
- Produces:
  - 可复现的测试/分析证据文件
  - 架构图 `docs/diagrams/architecture.png` 与数据流图 `docs/diagrams/data_flow.png`
  - 完整 5 章课程设计报告 `docs/课程设计报告.docx`
  - 14 页答辩 PPT `docs/终期答辩.pptx` 与 8–10 分钟讲稿 `docs/答辩讲稿.md`

**内容真实性约束：**
- 报告与 PPT 中的所有测试数量、页面统计、运行结果、部署 URL 必须来自 `docs/evidence/` 或 `docs/deployment-notes.md` 的真实输出；禁止编造引用、数据或“测试通过”结论。
- 封面/首页个人信息使用可替换占位符：`[姓名]`、`[学号]`、`[班级]`、`[指导教师]`、`[日期]`；除这些占位符外，交付文档中不得残留 `TBD`、`TODO`、`<...>` 等未填内容。
- 图表与幻灯片的视觉风格沿用 WebLens：暖纸底色 `#FAF8F3`、墨色 `#14213D`、青绿 `#0F766E`、琥珀 `#D97706`、衬线标题 + 无衬线正文。

- [ ] **Step 1: 归档真实测试与分析证据**

Run（Git Bash）：
```bash
mkdir -p docs/evidence
.venv/Scripts/python.exe -m pytest -v > docs/evidence/pytest.txt 2>&1
.venv/Scripts/python.exe -m pytest -m live -v > docs/evidence/live-test.txt 2>&1
.venv/Scripts/python.exe -m webinsight.cli --sample article_zh --out data/runs --top-n 15 > docs/evidence/cli-sample.txt 2>&1
DEFAULT_URL=$(.venv/Scripts/python.exe -c "from webinsight.pipeline import DEFAULT_EXAMPLE_URL; print(DEFAULT_EXAMPLE_URL)")
.venv/Scripts/python.exe -m webinsight.cli "$DEFAULT_URL" --out data/runs --top-n 15 > docs/evidence/cli-live.txt 2>&1
.venv/Scripts/python.exe - <<'PY'
from pathlib import Path
from webinsight.models import AnalysisOptions
from webinsight.pipeline import DEFAULT_EXAMPLE_URL, analyze_sample, analyze_url
from webinsight.storage import analysis_json_bytes

out = Path("docs/evidence")
sample = analyze_sample("article_zh", AnalysisOptions(top_n=15))
(out / "sample_analysis.json").write_bytes(analysis_json_bytes(sample))
live = analyze_url(DEFAULT_EXAMPLE_URL, AnalysisOptions(top_n=15))
(out / "live_analysis.json").write_bytes(analysis_json_bytes(live))
print("sample:", sample.stats)
print("live:", live.stats)
```
Expected: `pytest.txt` 显示全部非 live 用例 passed、live skipped；`live-test.txt` 显示 live 用例 passed（若默认 URL 不可达，按 Task 12 规则替换 URL、重跑并在记录中说明）；`cli-sample.txt` 以“分析完成”开头；`sample_analysis.json`、`live_analysis.json` 非空。若任一失败，先修复再继续，不得把失败文件当作通过证据。`docs/evidence/cloud-health.txt` 已在 Task 17 生成，确认其中 `result=pass` 且 `app_url=` 为真实地址。

- [ ] **Step 2: 生成架构图与数据流图**

创建 `scripts/build_diagrams.py`：
```python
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
        "GitHub 公开仓库 → Streamlit Community Cloud（main / app.py）",
        face=AMBER_BG, edge=AMBER, title_size=11,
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
        face="#FFFFFF", edge=TEAL, title_size=10, sub_size=7.8,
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
```
Run:
```bash
.venv/Scripts/python.exe scripts/build_diagrams.py
.venv/Scripts/python.exe - <<'PY'
from pathlib import Path
from PIL import Image
for name in ("architecture.png", "data_flow.png"):
    path = Path("docs/diagrams") / name
    with Image.open(path) as image:
        print(name, image.size, path.stat().st_size)
PY
```
Expected: 两张 PNG 生成且宽度 ≥ 1200 像素、文件非空。打开查看（或后续嵌入 PPT 时检查）确认无文字重叠、无方块乱码；若乱码，检查 `setup_chinese_font()` 返回的字体是否可用。

- [ ] **Step 3: 调用 docx skill 生成课程设计报告**

调用 `Skill` 工具加载 `docx`，按其完整流程创建 `docs/课程设计报告.docx`；如需要额外依赖，先安装到 `.venv`（例如 `.venv/Scripts/python.exe -m pip install python-docx -i https://pypi.tuna.tsinghua.edu.cn/simple`）。报告必须是可直接提交的完整 Word 文档，而不是大纲文件。

**封面（单独一页）**：
- 标题：`WebLens 网页内容采集与可视化分析平台`
- 副标题：`软件系统开发实训课程设计报告`
- 信息：`答辩人：[姓名]`、`学号：[学号]`、`班级：[班级]`、`指导教师：[指导教师]`、`日期：[日期]`
- 不得填入虚构姓名或日期；这些占位符是唯一允许保留的占位内容。

**排版要求**：A4 页面；正文中文宋体小四（12pt）、1.5 倍行距、首行缩进 2 字符；一级/二级/三级标题使用黑体并设置可更新目录；页脚居中页码；图、表居中并带编号与题注（如“图 3-1 …”“表 4-1 …”）；代码块使用等宽字体并带浅灰底纹；页面边距对称。

**章节结构与必须写入的真实内容**：

1. **第 1 章 绪论**
   - 1.1 研究背景与意义：网页是信息主要载体但噪声多、编码不一致、人工摘录低效；结合课程“请求—解析—清洗—可视化—部署”综合实训说明项目意义。
   - 1.2 国内外研究现状：概述网络爬虫与信息抽取（requests、BeautifulSoup、Readability 类正文抽取）、中文分词与词频分析（jieba、Counter）、可视化（ECharts、Pyecharts、Seaborn、Streamlit 组件）与低代码部署生态（Streamlit Community Cloud）；不编造文献，引用仅使用真实存在的官方文档/项目（见末节参考文献）。
   - 1.3 主要工作与报告结构：列出本项目完成的 6 个网页标签页、CLI 导出、测试与公网部署；概述后续 5 章安排。
2. **第 2 章 关键技术介绍**
   - 2.1 Python 语言优势：生态、可读性、跨平台、标准库与类型标注；说明本项目模块划分如何利用这些特性。
   - 2.2 Web 框架原理：
     - requests：HTTP 请求/响应、流式读取、重定向与超时重试；
     - BeautifulSoup：HTML 解析为树、节点选择与清理；
     - Streamlit：脚本重运行模型、侧边栏与 widget、`session_state`、标签页、`st.dataframe`/`st.line_chart`/`st.download_button`、自定义组件；
     - ECharts / streamlit-echarts：JSON option 配置、tooltip/legend/grid、JS 格式化函数；
     - Pyecharts：图表对象、Timeline、主题、`render()` 与 `dump_options()`。
   - 2.3 数据可视化方法：描述统计、词频与清洗漏斗（瀑布图）、段落指标的分布/回归/成对关系、域名构成环形图、分段对比时间轴；说明 `histplot` 替代已移除的 `distplot`，Pearson 相关仅描述线性相关而非因果，中文可视化需配置 CJK 字体。
3. **第 3 章 系统详细设计**
   - 3.1 网络爬虫模块：URL 安全校验（协议/端口/凭据/长度、DNS 全地址拦截、`session.trust_env=False`、手动重定向最多 3 跳）、请求头与流式上限 3 MiB、超时 (5s,15s)、重试策略、状态码到中文错误的映射、编码识别顺序（响应头→BOM→meta→chardet→UTF-8→GB18030→替换）、BeautifulSoup 正文选择策略与链接图片去重规则。配 `docs/diagrams/data_flow.png`。
   - 3.2 数据清洗与处理：`clean_text` 规则（去实体/URL/邮箱/标点/空白并小写，保留数字）、jieba 分词、内置与自定义停用词、最小词长与纯数字过滤、5 段清洗漏斗与 `WaterfallStage` 的含义；`clean_text` 保留数字、词元阶段过滤纯数字的原因；指标公式（段落字符/句子/平均句长/有效词数、短<80/中80–200/长>200、阅读分钟 `max(1, ceil(chars/400))`、域名 Top6+其他、三段词频）。
   - 3.3 数据可视化设计与实现：6 个标签页的信息架构；图表矩阵表（ECharts 瀑布图/水平柱/双折线/环形饼/词云、Seaborn 直方/回归/pairplot、Streamlit 原生 `line_chart` 与 `dataframe`、Pyecharts Timeline 4 主题）；瀑布图占位堆叠与 tooltip 字段；词云与 Timeline 内联 vendor 脚本避免 CDN；`export_timeline_html()` 调用 `render()` 后替换远端脚本的过程；视觉规范（暖纸、墨色、青绿、琥珀、衬线标题）与响应式 CSS。配 `docs/diagrams/architecture.png`。
   - 3.4 Web 应用开发和部署：项目目录结构表；核心数据结构表（`AnalysisOptions`、`FetchResult`、`PageDocument`、`WaterfallStage`、`MetricsBundle`、`AnalysisResult` 的关键字段、类型与用途）；一次分析从侧边栏到 `AnalysisResult` 再到 6 个标签页的流程；`session_state` 保存结果与错误/时间轴下载；失败时离线样例回退；导出文件清单（原始 HTML、清洗 TXT、分析 JSON、4 个 CSV、独立时间轴 HTML）；GitHub 公开仓库与 Streamlit Cloud 部署步骤、`requirements.txt`/`packages.txt` 作用、本地与云端验证方式。URL、commit 必须与 `docs/deployment-notes.md` 一致。
4. **第 4 章 系统测试与结果**
   - 4.1 模块测试用例：用表格列出模块（URL 安全、编码检测、抓取、解析、清洗、指标、ECharts 配置、Seaborn 图表、Pyecharts/词云、存储、CLI、UI 辅助函数、应用流程），每行包含“测试重点、关键用例/边界、结果”。结果必须对照 `docs/evidence/pytest.txt` 与 `docs/evidence/live-test.txt` 的真实统计，不得虚构数量。写清默认测试如何用伪造 session/resolver 隔离网络。
   - 4.2 系统集成测试：说明并记录 `AppTest` 离线流程测试、非法 URL 与离线回退测试、本地浏览器 E2E（6 标签页、主题切换、离线 HTML、下载、移动端）、云端 E2E（匿名访问、离线样例、在线 URL、安全拦截、移动端）以及真实网络 live 测试；给出通过/失败情况与发现的问题/修复（引用 `docs/deployment-notes.md`）。
   - 4.3 结果展示：插入真实截图（`docs/screenshots/local_landing.png`、`local_overview.png`、`local_words.png`、`local_structure.png`、`local_links.png`、`local_dynamic.png`、`local_exports.png`、`local_live_overview.png`、`local_mobile_overview.png` 及 `cloud_*.png`，按版面选取清晰可读的 8–12 张，每张配图注）；从 `docs/evidence/sample_analysis.json` 与 `live_analysis.json` 读取真实 stats，制作“离线样例 vs 在线网页”指标对比表（只填真实字段：字符数、有效词数、段落数、链接数、图片数、阅读分钟、编码及来源）；展示清洗后文本/词频/段落表节选与导出文件清单；说明测试局限（外部网站变化、依赖网络、仅静态 HTML）。
5. **第 5 章 总结与展望**
   - 5.1 项目小结：对照课程知识点总结完成情况（requests/BS4/chardet/存储/清洗/正则/jieba/Counter/四类可视化/Streamlit/GitHub/Streamlit Cloud），说明工程收获。
   - 5.2 功能扩展建议：多页/站点级采集与队列限速、PDF/Word 报告导出、历史记录与对比、主题聚类/关键词抽取、PDF 与图片 OCR、自定义主题与更多语言、缓存与可观测性。
   - 5.3 应用前景展望：教育科研、内容运营、编辑辅助、信息无障碍与媒体监测等场景；强调遵守 robots、版权与个人信息保护，不绕过反爬。
- **参考文献**（单独起页，真实可访问的官方文档/项目，按规范格式列出）：
  - Python Software Foundation. Python 3 Documentation — `https://docs.python.org/3/`
  - Requests 官方文档 — `https://requests.readthedocs.io/`
  - Beautiful Soup 官方文档 — `https://www.crummy.com/software/BeautifulSoup/bs4/doc/`
  - chardet 项目文档 — `https://chardet.readthedocs.io/`
  - jieba 项目 — `https://github.com/fxsjy/jieba`
  - pandas 官方文档 — `https://pandas.pydata.org/docs/`
  - Streamlit 官方文档 — `https://docs.streamlit.io/`
  - streamlit-echarts 项目 — `https://github.com/andfanilo/streamlit-echarts`
  - Apache ECharts 官方文档 — `https://echarts.apache.org/handbook/`
  - echarts-wordcloud 项目 — `https://github.com/ecomfe/echarts-wordcloud`
  - Seaborn 官方文档 — `https://seaborn.pydata.org/`
  - Matplotlib 官方文档 — `https://matplotlib.org/stable/`
  - Pyecharts 官方文档 — `https://pyecharts.org/`
  - Streamlit Community Cloud 文档 — `https://docs.streamlit.io/deploy/streamlit-community-cloud`
  - pytest 官方文档 — `https://docs.pytest.org/`

**报告验证**：
```bash
.venv/Scripts/python.exe - <<'PY'
from docx import Document
doc = Document("docs/课程设计报告.docx")
text = "\n".join(p.text for p in doc.paragraphs)
for forbidden in ("TBD", "TODO", "待补充", "待填写"):
    assert forbidden not in text, forbidden
print("paragraphs:", len(doc.paragraphs))
print("tables:", len(doc.tables))
print("inline_shapes:", len(doc.inline_shapes))
print("chars:", len(text))
assert len(doc.tables) >= 4, "至少包含测试用例表、指标对比表、数据结构表等 4 个表格"
assert len(doc.inline_shapes) >= 8, "至少嵌入 8 张真实截图/图表"
assert len(text) >= 8000, "正文不少于 8000 字"
PY
```
Expected: 输出段落、表格、图片与正文字符数统计且无禁止占位词，各项断言通过（表格 ≥ 4、嵌入图片 ≥ 8、正文 ≥ 8000 字）。若环境具备 LibreOffice（`soffice`）或 Word COM，导出 PDF/逐页检查排版；若不具备，用 docx skill 的校验流程并人工检查关键页面的表格与图片宽度不超出页边距。

- [ ] **Step 4: 生成答辩 PPT**

先确保依赖可用：
```bash
.venv/Scripts/python.exe -m pip install "python-pptx>=1.0,<2" -i https://pypi.tuna.tsinghua.edu.cn/simple
```
创建 `scripts/build_slides.py`：
```python
"""Build the 14-slide final defense deck from real screenshots and evidence."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

OUT_PATH = ROOT / "docs" / "终期答辩.pptx"
SHOTS = ROOT / "docs" / "screenshots"
EVIDENCE = ROOT / "docs" / "evidence"

PAPER, INK, BODY, MUTED, LINE = "FAF8F3", "14213D", "1F2937", "64748B", "E5E1D8"
TEAL, TEAL_BG, AMBER, AMBER_BG, WHITE = "0F766E", "E6F4F0", "D97706", "FFF7ED", "FFFFFF"
FONT, MONO = "Microsoft YaHei", "Consolas"


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value.lstrip("#"))


def _style_run(run, size, color, bold=False, font=FONT, italic=False, ea_font=None):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = rgb(color)
    r_pr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        node = r_pr.find(qn(tag))
        if node is None:
            node = r_pr.makeelement(qn(tag), {})
            r_pr.append(node)
        node.set("typeface", ea_font or font)


def _rect(slide, x, y, w, h, fill, line=None, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    if rounded:
        shape.adjustments[0] = 0.08
    return shape


def _text(slide, x, y, w, h, text, size=18, color=BODY, bold=False, align=PP_ALIGN.LEFT,
          anchor=MSO_ANCHOR.TOP, font=FONT, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(0.02)
    frame.margin_top = frame.margin_bottom = Inches(0.02)
    frame.vertical_anchor = anchor
    for index, line in enumerate(str(text).split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.line_spacing = 1.18
        run = paragraph.add_run()
        run.text = line
        _style_run(run, size, color, bold, font, italic)
    return box


def _bullets(slide, x, y, w, h, items, size=16, color=BODY, gap=10):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(0.02)
    frame.margin_top = frame.margin_bottom = Inches(0.02)
    for index, (head, body) in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.line_spacing = 1.22
        paragraph.space_after = Pt(gap)
        marker = paragraph.add_run()
        marker.text = "• "
        _style_run(marker, size, AMBER, True)
        if head:
            run_head = paragraph.add_run()
            run_head.text = head
            _style_run(run_head, size, TEAL, True)
        if body:
            run_body = paragraph.add_run()
            run_body.text = ("  " if head else "") + body
            _style_run(run_body, size, color)
    return box


def _notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def _new_slide(prs, title, kicker):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide.background.fill
    background.solid()
    background.fore_color.rgb = rgb(PAPER)
    _rect(slide, 0.6, 0.5, 0.55, 0.07, TEAL)
    _text(slide, 0.6, 0.65, 11.5, 0.3, kicker, 10.5, TEAL, True)
    _text(slide, 0.6, 0.95, 12.1, 0.75, title, 29, INK, True)
    _rect(slide, 0.6, 1.78, 12.13, 0.02, LINE)
    return slide


def _footer(slide, number):
    _text(slide, 0.6, 7.08, 8.0, 0.25, "WebLens · 网页内容采集与可视化分析平台", 9.5, MUTED)
    _text(slide, 12.0, 7.08, 0.75, 0.25, f"{number:02d}", 9.5, MUTED, align=PP_ALIGN.RIGHT)


def _pick(*names):
    for name in names:
        for folder in (SHOTS, ROOT / "docs"):
            candidate = folder / name
            if candidate.exists():
                return candidate
    raise FileNotFoundError(f"缺少截图：{names}；请先完成任务 16/17 的浏览器验收")


def _add_image(slide, path, x, y, w, h, border=True):
    if border:
        _rect(slide, x, y, w, h, WHITE, LINE, rounded=True)
    with Image.open(path) as image:
        iw, ih = image.size
    scale = min(w / iw, h / ih)
    nw, nh = iw * scale, ih * scale
    left = x + (w - nw) / 2
    top = y + (h - nh) / 2
    slide.shapes.add_picture(str(path), Inches(left), Inches(top), width=Inches(nw), height=Inches(nh))


def _code_box(slide, x, y, w, h, lines, size=12):
    _rect(slide, x, y, w, h, INK, rounded=True)
    box = slide.shapes.add_textbox(Inches(x + 0.2), Inches(y + 0.16), Inches(w - 0.4), Inches(h - 0.32))
    frame = box.text_frame
    frame.word_wrap = True
    for index, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.line_spacing = 1.2
        run = paragraph.add_run()
        run.text = line
        _style_run(run, size, "E2E8F0", False, MONO, ea_font=FONT)


def _table(slide, x, y, w, h, headers, rows, col_widths):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    for index, width in enumerate(col_widths):
        table.columns[index].width = Inches(width)
    for c, head in enumerate(headers):
        cell = table.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb(TEAL)
        cell.margin_left = cell.margin_right = Inches(0.08)
        cell.margin_top = cell.margin_bottom = Inches(0.05)
        paragraph = cell.text_frame.paragraphs[0]
        run = paragraph.add_run()
        run.text = head
        _style_run(run, 12, WHITE, True)
    for r, row in enumerate(rows, start=1):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(WHITE if r % 2 else "F5F2EA")
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            paragraph = cell.text_frame.paragraphs[0]
            run = paragraph.add_run()
            run.text = str(value)
            _style_run(run, 10.5, BODY, c == 0)


def _summary_line(path: Path, fallback: str) -> str:
    if not path.exists():
        return fallback
    lines = []
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        clean = raw.strip("= \t")
        if (" passed" in clean or " failed" in clean or " error" in clean) and " in " in clean:
            lines.append(clean)
    if not lines:
        return fallback
    return re.sub(r"\s+in\s+[0-9.]+s.*$", "", lines[-1])


def _read_kv(path: Path, key: str, fallback: str) -> str:
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip()
    return fallback


def slide_cover(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(INK)
    _rect(slide, 0, 0, 0.18, 7.5, TEAL)
    _rect(slide, 0.8, 1.35, 0.08, 2.6, AMBER)
    _text(slide, 1.15, 1.3, 10.5, 0.4, "SOFTWARE ENGINEERING PRACTICUM · FINAL DEFENSE", 12, "5EEAD4", True)
    _text(slide, 1.15, 1.85, 11.0, 1.7, "WebLens 网页内容采集\n与可视化分析平台", 42, PAPER, True)
    _text(slide, 1.15, 3.75, 10.5, 0.5, "一个公开 URL，完成抓取、清洗、词频分析与多引擎可视化", 18, "CBD5E1")
    _text(slide, 1.15, 5.25, 10.5, 0.4, "答辩人：[姓名]   学号：[学号]   班级：[班级]", 14, PAPER)
    _text(slide, 1.15, 5.7, 10.5, 0.4, "指导教师：[指导教师]   日期：[日期]", 14, "CBD5E1")
    _text(slide, 10.0, 6.85, 2.7, 0.3, "GitHub · Streamlit Cloud", 10, "94A3B8", align=PP_ALIGN.RIGHT)
    _notes(
        slide,
        "【0:00–0:40】各位老师好，我是[姓名]，来自[班级]。我汇报的实训项目是 WebLens 网页内容采集与可视化分析平台。"
        "项目从用户输入一个公开网页地址开始，自动完成安全校验、抓取解码、正文解析、中文清洗分词、词频统计和可视化，"
        "并部署到 Streamlit Community Cloud，可以通过公开链接直接访问。下面开始汇报。",
    )


def slide_agenda(prs):
    slide = _new_slide(prs, "汇报目录", "AGENDA")
    items = [
        ("01", "项目背景与目标", "信息过载、课程综合目标与产品定位"),
        ("02", "系统架构与技术选型", "分层架构、端到端数据流、requests / BeautifulSoup / Streamlit / ECharts"),
        ("03", "核心实现与功能演示", "安全抓取、编码识别、清洗分词漏斗、多引擎可视化、6 个标签页"),
        ("04", "测试与质量保障", "分层自动化测试、集成与真实网络测试、云端验收"),
        ("05", "部署上线与总结展望", "GitHub、Streamlit Cloud、不足与后续扩展"),
    ]
    for index, (number, title, subtitle) in enumerate(items):
        y = 2.08 + index * 0.93
        _text(slide, 0.7, y, 0.8, 0.55, number, 26, TEAL, True)
        _text(slide, 1.65, y - 0.02, 10.9, 0.4, title, 19, INK, True)
        _text(slide, 1.65, y + 0.38, 10.9, 0.34, subtitle, 12, MUTED)
        if index < len(items) - 1:
            _rect(slide, 1.65, y + 0.8, 10.9, 0.01, LINE)
    _footer(slide, 2)
    _notes(slide, "【0:40–1:10】汇报分为五个部分：先说明项目背景与目标，再介绍系统架构和技术选型，随后演示核心功能与实现，接着汇报测试和部署结果，最后总结不足与展望。")


def slide_background(prs):
    slide = _new_slide(prs, "项目背景与目标：把网页变成可解释的数据", "CONTEXT & GOALS")
    cards = [
        ("背景与痛点", TEAL, [
            ("噪声多：", "导航、广告、脚本淹没正文；"),
            ("编码乱：", "UTF-8 与 GBK 混杂，复制易乱码；"),
            ("效率低：", "人工摘录、分词与统计耗时。"),
        ]),
        ("我们的方案", AMBER, [
            ("输入：", "公开 URL 或内置离线样例与参数；"),
            ("处理：", "抓取 → 解析 → 清洗分词 → 指标；"),
            ("输出：", "6 个标签页、图表与 8 类下载。"),
        ]),
        ("目标与边界", TEAL, [
            ("范围：", "单页、即时分析，无账号无数据库；"),
            ("边界：", "仅公开静态 HTML，拦截内网与非法跳转；"),
            ("可复现：", "离线样例兜底，本地与云端一致。"),
        ]),
    ]
    for index, (title, accent, bullets) in enumerate(cards):
        x = 0.6 + index * 4.12
        _rect(slide, x, 2.1, 3.84, 3.7, WHITE, LINE, rounded=True)
        _rect(slide, x, 2.1, 3.84, 0.08, accent)
        _text(slide, x + 0.24, 2.32, 3.36, 0.4, title, 18, INK, True)
        _bullets(slide, x + 0.2, 2.9, 3.46, 2.7, bullets, size=12.5, gap=8)
    _rect(slide, 0.6, 6.08, 12.13, 0.62, TEAL_BG, rounded=True)
    _text(slide, 0.82, 6.2, 11.7, 0.36, "项目定位：课程综合实训 + 轻量内容分析工具 —— 可测试、可解释、可公开访问的端到端作品。", 12.5, TEAL, True)
    _footer(slide, 3)
    _notes(
        slide,
        "【1:10–2:10】网页是主要的信息载体，但正文常被导航、广告和脚本淹没，编码不统一，人工整理效率很低。"
        "WebLens 的方案是输入一个公开 URL 或选择离线样例，自动完成抓取、解析、清洗分词和指标计算，输出 6 个标签页与多种下载文件。"
        "目标范围很明确：单页即时分析，只处理公开静态 HTML，不需要账号和数据库，并且用离线样例保证演示可复现。",
    )


def slide_dataflow(prs):
    slide = _new_slide(prs, "总体方案：8 个阶段组成端到端数据流", "SOLUTION & DATA FLOW")
    _add_image(slide, ROOT / "docs" / "diagrams" / "data_flow.png", 0.7, 2.0, 11.95, 4.25, border=False)
    _text(slide, 0.6, 6.5, 12.13, 0.3, "输入 → 安全校验 → 抓取解码 → 解析 → 清洗分词 → 指标 → 可视化与导出", 12, MUTED, align=PP_ALIGN.CENTER)
    _footer(slide, 4)
    _notes(
        slide,
        "【2:10–3:10】整体数据流分为 8 个阶段。第一，接收 URL 或离线样例以及 Top N、最小词长、停用词和主题参数。"
        "第二，对 URL 做语法和 SSRF 安全校验。第三，手动处理重定向并流式抓取。第四，按响应头、BOM、HTML meta、chardet 和兜底顺序识别编码。"
        "第五，用 BeautifulSoup 抽取正文、段落、链接和图片。第六，正则清洗、停用词过滤、jieba 分词和 Counter 计数，形成 5 段词频漏斗。"
        "第七，计算页面和段落指标，并按开篇、中段、结尾切片。最后，由图表引擎渲染，同时支持 CSV、JSON、TXT、HTML 等导出。",
    )


def slide_architecture(prs):
    slide = _new_slide(prs, "系统架构：UI、管线、图表与导出的清晰分层", "ARCHITECTURE")
    _add_image(slide, ROOT / "docs" / "diagrams" / "architecture.png", 0.6, 2.2, 7.65, 4.25, border=False)
    bullets = [
        ("展示层", "app.py + ui/layout + 6 个标签页；侧边栏参数与结果状态保存在 session_state。"),
        ("核心管线", "url_safety → fetcher → parser → cleaner → metrics，全部由 pipeline.py 编排。"),
        ("输出层", "charts 负责 4 类图表；storage 负责 JSON/CSV/TXT 序列化，cli.py 复用同一管线。"),
        ("部署", "公开 GitHub 仓库连接 Streamlit Cloud，main 分支推送即自动重建。"),
        ("隔离设计", "外部请求与 DNS 解析可注入测试替身，异常统一转为带建议的中文错误。"),
    ]
    _bullets(slide, 8.55, 2.05, 4.2, 4.7, bullets, size=13.5, gap=9)
    _footer(slide, 5)
    _notes(
        slide,
        "【3:10–4:10】架构上分为四层。展示层是 Streamlit 应用，负责侧边栏参数、错误卡片和 6 个结果标签页。"
        "核心处理管线由 pipeline.py 串联安全校验、抓取解码、页面解析、清洗分词和指标计算，每一步都有独立模块和单元测试。"
        "输出层中，charts 封装 ECharts、Seaborn、Streamlit 原生图表和 Pyecharts，storage 负责所有导出，CLI 复用同一套管线。"
        "部署上，GitHub 公开仓库连接 Streamlit Cloud，向 main 推送后自动重建。这样的分层让模块边界清晰，也方便测试时注入假的 session 和 DNS 解析器。",
    )


def slide_demo_overview(prs):
    slide = _new_slide(prs, "功能演示：页面总览与词频分析", "DEMO 01")
    left = _pick("cloud_overview.png", "local_overview.png")
    right = _pick("cloud_words.png", "local_words.png")
    _add_image(slide, left, 0.6, 1.98, 5.95, 3.75)
    _add_image(slide, right, 6.78, 1.98, 5.95, 3.75)
    _text(slide, 0.6, 5.86, 5.95, 0.6, "页面总览：6 个 KPI 卡片、编码与耗时信息、清洗漏斗瀑布图、高频词 Top 10。", 11.5, BODY)
    _text(slide, 6.78, 5.86, 5.95, 0.6, "词频分析：水平柱状图、ECharts 词云、词频明细表与清洗文本预览/下载。", 11.5, BODY)
    _text(slide, 0.6, 6.62, 12.13, 0.3, "同一份 AnalysisResult 驱动 6 个标签页；调整参数后重新分析即可刷新全部视图。", 12, TEAL, True, align=PP_ALIGN.CENTER)
    _footer(slide, 6)
    _notes(
        slide,
        "【4:10–5:10】这一页是云端运行的真实截图。左侧是页面总览：顶部 6 个 KPI 展示正文字符、有效词、段落、链接、图片和估算阅读时间；"
        "下面展示页面标题、编码来源与耗时，再用瀑布图展示清洗漏斗：从 jieba 原始词元，到去内置停用词、去自定义停用词、过滤过短词和纯数字，最后得到有效词。"
        "右侧是词频分析标签页：水平柱状图显示 Top N 词频，词云用内联的 ECharts 词云扩展渲染，下方是明细表和清洗文本预览。"
        "这里特别说明，正文清洗保留数字，纯数字是在词元过滤阶段被剔除的，这样漏斗每一阶段的变化都有意义。",
    )


def slide_demo_more(prs):
    slide = _new_slide(prs, "功能演示：篇章结构、动态图表与导出", "DEMO 02")
    left = _pick("cloud_structure.png", "local_structure.png")
    right = _pick("cloud_dynamic.png", "local_dynamic.png")
    _add_image(slide, left, 0.6, 1.98, 5.95, 3.75)
    _add_image(slide, right, 6.78, 1.98, 5.95, 3.75)
    _text(slide, 0.6, 5.86, 5.95, 0.6, "篇章结构：双折线、累计字符 st.line_chart、Seaborn 直方图/回归图/pairplot 与段落表。", 11.5, BODY)
    _text(slide, 6.78, 5.86, 5.95, 0.6, "动态图表：Pyecharts Timeline 展示开篇/中段/结尾 Top 10，支持 4 套主题与离线 HTML。", 11.5, BODY)
    _text(slide, 0.6, 6.62, 12.13, 0.3, "链接域名环形饼图、链接/图片明细与 JSON、TXT、原始 HTML、4 个 CSV、独立时间轴 HTML 共 8 类下载。", 12, TEAL, True, align=PP_ALIGN.CENTER)
    _footer(slide, 7)
    _notes(
        slide,
        "【5:10–6:00】第二个演示页覆盖篇章结构、动态图表和导出。左侧结构页中，双折线对比每个段落的字符数和有效词数，"
        "原生 st.line_chart 显示累计字符数，Seaborn 负责段落长度分布、长度与有效词数的回归图——图上标出 Pearson 相关系数——以及四个指标的成对关系图，成对关系图会均匀抽样，避免段落太多导致渲染缓慢。"
        "右侧动态图表使用 Pyecharts Timeline，按开篇、中段、结尾三段展示 Top 10 高频词，可以在 LIGHT、DARK、MACARONS、CHALK 四套主题间切换。"
        "点击生成独立 HTML 后，后端先调用 render() 再替换远端脚本为内联脚本，下载后可以离线打开并拖动时间轴。链接域名饼图、链接和图片表格，以及各类下载都已验证。",
    )


def slide_core_fetch(prs):
    slide = _new_slide(prs, "核心技术一：安全抓取与编码识别", "CORE 01")
    bullets = [
        ("五道安全闸：", "仅 http/https、80/443 端口、无 URL 凭据、长度 ≤ 2048；解析全部 DNS 地址，拒绝回环/私网/链路本地/组播/保留/未指定与 IPv4 映射地址。"),
        ("逐跳重定向：", "禁用 requests 自动跳转，手动最多 3 跳，每跳重新解析域名并校验，检测循环与非法跳转。"),
        ("流式上限与重试：", "仅 GET；固定 UA/Accept/Accept-Language；上限 3 MiB；超时 (5s, 15s)；仅连接错误与 5xx 重试一次。"),
        ("编码优先链：", "响应头 charset → BOM → HTML meta → chardet（前 64KB，置信度 ≥ 0.5）→ UTF-8 → GB18030 → 替换解码。"),
        ("错误映射：", "状态码、超时、非 HTML、空正文等统一转为带建议的中文错误卡片；应用不崩溃、不泄露堆栈。"),
    ]
    _bullets(slide, 0.6, 2.0, 6.35, 4.8, bullets, size=13.2, gap=8)
    _code_box(slide, 7.2, 2.05, 5.5, 4.35, [
        "# 1) URL 语法与 SSRF 校验",
        "validate_url_syntax(url)",
        "resolve_and_validate(host)   # 全部地址",
        "",
        "# 2) 手动重定向 + 流式读取",
        "resp = session.get(cur, stream=True,",
        "                   timeout=(5, 15))",
        "",
        "# 3) 编码优先链",
        "响应头 → BOM → meta → chardet → 兜底",
        "",
        "# 4) 超限 / 超时 / 非 HTML → 中文错误",
    ], size=11.5)
    _footer(slide, 8)
    _notes(
        slide,
        "【6:00–6:50】第一项核心技术是安全抓取。因为应用接受用户输入的 URL，必须防止 SSRF：我们只允许 http/https 的 80 和 443 端口，不允许 URL 携带凭据，解析域名得到的全部地址都要检查，拦截回环、私网、链路本地、组播、保留地址以及 IPv4 映射地址，并且关闭 requests 对环境代理的自动信任。"
        "重定向不使用自动跳转，而是手动跟随，最多 3 跳，每一跳都重新做安全校验，避免外网地址跳转到内网。"
        "抓取只发 GET，带明确的请求头和超时，以流式读取限制 3 MiB；只有连接错误和 5xx 重试一次，普通超时和 4xx 不重试。"
        "解码顺序依次尝试响应头、BOM、HTML meta、chardet，再到 UTF-8、GB18030 和替换解码；gb2312 和 gbk 会归一到 gb18030，避免生僻字解码失败。所有已知异常都会转成带建议的中文提示。",
    )


def slide_core_clean(prs):
    slide = _new_slide(prs, "核心技术二：正文解析、清洗与词频漏斗", "CORE 02")
    _code_box(slide, 0.6, 2.05, 5.5, 4.35, [
        "soup = BeautifulSoup(html, \"html.parser\")",
        "# 正文优先：article / main / [role=main]",
        "# 否则对 div/section 的块级文本评分",
        "",
        "# 字符清洗保留数字；纯数字在词元阶段过滤",
        "clean = clean_text(document.main_text, options)",
        "",
        "# jieba 分词 + Counter + 五段漏斗",
        "原始词元 → 去内置停用词 → 去自定义停用词",
        "→ 过短词与纯数字 → 最终有效词",
    ], size=11.5)
    bullets = [
        ("正文抽取：", "复制 DOM 后移除 script/style/nav/header/footer/aside/form/iframe 等噪声；优先 article/main/[role=main]，否则按块级文本长度评分；抽取 h1–h4、p、li、blockquote，至少 10 字并相邻去重。"),
        ("链接与图片：", "从原始 DOM 提取，仅保留 http/https、去 fragment、去重；记录锚文本、域名、是否站内；图片记录 src、alt 与域名。"),
        ("清洗与分词：", "去除实体、URL、邮箱、符号、下划线并折叠空白；jieba 分词后依次过滤内置停用词（可关）、自定义停用词、最小词长与纯数字。"),
        ("指标与切片：", "段落字符数/句子数/平均句长/有效词数、短<80/中 80–200/长>200、阅读分钟 max(1, ceil(字符/400))、域名 Top6+其他、开篇/中段/结尾各 Top 10。"),
        ("漏斗可解释：", "瀑布图首尾柱表示剩余量，中间柱表示该步减少量；tooltip 同时给出减少、剩余和过滤说明。"),
    ]
    _bullets(slide, 6.4, 2.0, 6.35, 4.8, bullets, size=12.4, gap=7)
    _footer(slide, 9)
    _notes(
        slide,
        "【6:50–7:40】第二项核心技术是解析、清洗与词频漏斗。解析时先记录标题、描述、语言和标题层级，再复制 DOM 去掉脚本、样式、导航、页脚等噪声。"
        "正文容器优先选择 article、main 或 role=main；没有时给 div 和 section 的块级文本长度评分。最终抽取标题、段落、列表项和引用块，要求至少 10 个字并做相邻去重。"
        "链接和图片从原始 DOM 提取，只保留 http/https，去重并记录域名和是否站内。"
        "清洗阶段先去除 HTML 实体、URL、邮箱、标点和多余空白，再交给 jieba 分词，依次过滤内置停用词、自定义停用词、过短词与纯数字。这里保留数字到词元阶段再过滤，是为了让瀑布图的每一步减少都有明确原因，也让用户能看懂参数对结果的影响。",
    )


def slide_core_charts(prs):
    slide = _new_slide(prs, "核心技术三：四类可视化引擎与统一数据源", "CORE 03")
    headers = ["引擎 / 组件", "图表与实现", "数据对象与交互"]
    rows = [
        ("streamlit-echarts", "瀑布图、水平柱状图、双折线图、环形饼图", "清洗漏斗 / 高频词 / 段落趋势 / 域名分布；JS tooltip 展示减少量、剩余量与占比"),
        ("Seaborn", "histplot（含 KDE）、regplot、pairplot", "段落长度分布、字符数与有效词数回归（Pearson r）、四指标成对关系（均匀抽样 ≤ 60 段）"),
        ("Streamlit 原生", "st.line_chart、st.dataframe、widgets", "累计正文字符数、词频/段落/链接/图片明细、参数与主题交互"),
        ("Pyecharts + ECharts 词云", "Timeline 动态柱状图（4 套主题）、词云", "开篇/中段/结尾 Top 10 词频；内联 vendor 脚本，支持离线 HTML 导出与保存图片"),
    ]
    _table(slide, 0.6, 2.02, 12.13, 3.35, headers, rows, [2.45, 3.45, 6.23])
    _rect(slide, 0.6, 5.68, 5.95, 1.08, TEAL_BG, rounded=True)
    _text(slide, 0.8, 5.8, 5.55, 0.28, "统一视觉语言", 12, TEAL, True)
    _text(slide, 0.8, 6.12, 5.55, 0.55, "暖纸 #FAF8F3 · 墨色 #14213D · 青绿 #0F766E · 琥珀 #D97706；响应式卡片与 4 套主题。", 10.5, BODY)
    _rect(slide, 6.78, 5.68, 5.95, 1.08, AMBER_BG, rounded=True)
    _text(slide, 6.98, 5.8, 5.55, 0.28, "无 CDN 依赖的离线导出", 12, AMBER, True)
    _text(slide, 6.98, 6.12, 5.55, 0.55, "ECharts 5.5.1 与 echarts-wordcloud 2.1.0 内联；render() 后替换远端脚本，生成可离线打开的时间轴。", 10.5, BODY)
    _footer(slide, 10)
    _notes(
        slide,
        "【7:40–8:20】可视化部分覆盖课程要求的四类引擎。streamlit-echarts 负责瀑布图、水平柱状图、双折线和环形饼图，重点在配置项：瀑布图用透明占位柱堆叠，让中间柱从正确高度起步，tooltip 通过 JS 格式化函数同时展示减少量、剩余量和说明。"
        "Seaborn 使用 histplot 替代已移除的 distplot，绘制带 KDE 的直方图；regplot 显示回归线并计算 Pearson 相关系数；pairplot 展示四个段落指标的关系，并对段落均匀抽样，最多 60 条。"
        "Streamlit 原生图表负责累计字符数线图、数据表和所有交互控件。Pyecharts 负责动态时间轴，支持四套主题；ECharts 词云和 Pyecharts 页面都内联仓库内的 vendor 脚本，因此不依赖公共 CDN，离线 HTML 也能交互。",
    )


def slide_testing(prs):
    slide = _new_slide(prs, "测试与质量保障：分层测试，真实证据", "QUALITY")
    bullets = [
        ("分层覆盖：", "URL 安全、编码、抓取、解析、清洗、指标、四类图表、存储、CLI、UI 辅助函数均有单元测试；管线与 AppTest 覆盖集成流程。"),
        ("网络隔离：", "抓取测试注入伪造 session 与 DNS resolver，默认测试完全离线；真实网络用例用 pytest -m live 单独运行。"),
        ("安全回归：", "内网/回环地址、重定向循环、超限响应、超时、非法编码、空正文、非 HTML 等异常路径均有断言和中文提示。"),
        ("前端安全：", "抓取文本统一 html.escape 后进入自定义 HTML；不执行抓取页面脚本，不使用 unsafe_allow_html 渲染原始正文。"),
        ("端到端验收：", "本地与云端浏览器分别验证 6 个标签页、主题切换、离线 HTML、CSV/JSON/TXT 下载、非法 URL 回退和移动端布局。"),
    ]
    _bullets(slide, 0.6, 2.0, 6.2, 4.8, bullets, size=13, gap=8)
    pytest_summary = _summary_line(EVIDENCE / "pytest.txt", "运行 pytest 生成统计（docs/evidence/pytest.txt）")
    live_summary = _summary_line(EVIDENCE / "live-test.txt", "运行 pytest -m live 生成统计")
    cards = [
        ("自动化测试 · pytest", pytest_summary, TEAL, TEAL_BG),
        ("真实网络端到端 · pytest -m live", live_summary, AMBER, AMBER_BG),
        ("证据归档", "pytest / live / CLI / 分析 JSON / 云端健康检查均保存在 docs/evidence/", MUTED, WHITE),
    ]
    for index, (label, value, accent, fill) in enumerate(cards):
        y = 2.02 + index * 1.55
        _rect(slide, 7.15, y, 5.58, 1.38, fill, LINE, rounded=True)
        _rect(slide, 7.15, y, 0.08, 1.38, accent)
        _text(slide, 7.42, y + 0.16, 5.1, 0.28, label, 11.5, accent, True)
        _text(slide, 7.42, y + 0.54, 5.1, 0.68, value, 14 if index < 2 else 11.5, INK if index < 2 else BODY, index < 2)
    _footer(slide, 11)
    _notes(
        slide,
        "【8:20–9:00】测试采用分层策略。单元测试覆盖安全校验、编码识别、抓取重试、解析、清洗、指标公式、各类图表配置、存储和 CLI；"
        "集成测试用伪造的 session 和 DNS resolver 隔离网络，再用 Streamlit AppTest 走通离线样例和非法 URL 回退流程；另外有标记为 live 的真实网络测试，只在实际联网时单独运行。"
        "安全相关边界都有回归用例，例如内网地址、重定向到私网、响应超过 3 MiB、连接超时、无 meta 的中文编码和只含停用词的页面。右侧是本次交付时真实测试输出的统计，完整日志保存在 docs/evidence 目录中。"
        "本地和云端浏览器也分别做了端到端验收，确认图表渲染、下载、主题切换和移动端布局。",
    )


def slide_deploy(prs):
    slide = _new_slide(prs, "部署上线：GitHub 公开仓库 → Streamlit Cloud", "DEPLOYMENT")
    bullets = [
        ("GitHub 公开仓库：", "main 分支提交完整代码、测试、vendor 资源与文档；不提交 secrets、虚拟环境与运行产物。"),
        ("Streamlit Cloud：", "连接仓库 main 分支与 app.py；requirements.txt 安装依赖，packages.txt 安装 fonts-noto-cjk 中文字体。"),
        ("无 CDN 依赖：", "ECharts 词云与 Pyecharts 时间轴内联仓库脚本，本地、云端与离线导出表现一致。"),
        ("持续部署流程：", "本地全量测试 → git push → 云端自动重建 → 浏览器回归验证（离线样例、在线 URL、安全错误、移动端）。"),
    ]
    _bullets(slide, 0.6, 2.0, 5.45, 3.05, bullets, size=13, gap=8)
    app_url = _read_kv(EVIDENCE / "cloud-health.txt", "app_url", "见 docs/evidence/cloud-health.txt")
    repo_url = _read_kv(EVIDENCE / "cloud-health.txt", "repo_url", "见 docs/evidence/cloud-health.txt")
    _rect(slide, 0.6, 5.16, 5.45, 1.76, AMBER_BG, LINE, rounded=True)
    _rect(slide, 0.6, 5.16, 0.08, 1.76, AMBER)
    _text(slide, 0.86, 5.26, 5.0, 0.25, "公开访问", 11, AMBER, True)
    _text(slide, 0.86, 5.55, 5.0, 0.5, app_url, 11, INK, True)
    _text(slide, 0.86, 6.08, 5.0, 0.4, repo_url, 10.5, BODY)
    _text(slide, 0.86, 6.55, 5.0, 0.3, "公开链接无需登录；首次访问可能需等待冷启动。", 9.5, MUTED)
    cloud_shot = _pick("cloud_overview.png", "cloud_landing.png", "local_overview.png")
    _add_image(slide, cloud_shot, 6.25, 2.0, 6.48, 4.3)
    _text(slide, 6.25, 6.4, 6.48, 0.32, "Streamlit Community Cloud 上的真实运行截图；完整部署记录见 docs/deployment-notes.md。", 10.5, MUTED)
    _footer(slide, 12)
    _notes(
        slide,
        "【9:00–9:35】部署方面，代码推送到公开 GitHub 仓库的 main 分支，Streamlit Cloud 直接连接仓库根目录的 app.py，推送后自动重建。"
        "依赖清单 requirements.txt 安装 Python 库，packages.txt 安装 Noto CJK 中文字体，避免云端图表中文变成方块。词云和 Pyecharts 需要的 ECharts 脚本已经内联进仓库，所以云端和离线导出不依赖外部 CDN。"
        "部署完成后，我们在云端浏览器重新跑了一遍离线样例、在线 URL、非法地址拦截、下载和移动端检查，并保留了公开链接与健康检查证据。",
    )


def slide_summary(prs):
    slide = _new_slide(prs, "总结与展望：从课程知识点到可访问的产品", "SUMMARY & OUTLOOK")
    cards = [
        ("项目成果", TEAL, [
            ("完整链路：", "公开 URL 与离线样例均可完成抓取、解析、清洗、词频与可视化。"),
            ("课程覆盖：", "requests、BeautifulSoup、chardet、存储、正则、jieba、Counter、四类可视化、Streamlit、GitHub 与 Cloud。"),
            ("工程交付：", "单元/集成/真实网络测试、CLI、部署记录、报告与答辩材料齐备。"),
        ]),
        ("不足与边界", AMBER, [
            ("静态首屏：", "不渲染 JavaScript 站点，不处理登录墙与付费墙。"),
            ("单页即时：", "不跨页爬取，不保存历史记录，不提供并发任务队列。"),
            ("通用启发式：", "正文抽取对导航型、列表型页面效果有限；外站可达性受网络影响。"),
        ]),
        ("后续扩展", TEAL, [
            ("采集能力：", "多页/站点级范围、队列限速与 robots 合规检查。"),
            ("分析深度：", "关键词/主题聚类、实体与情感分析、多语言分析。"),
            ("产品化：", "PDF/Word 报告导出、历史对比、缓存、监控与自定义主题。"),
        ]),
    ]
    for index, (title, accent, bullets) in enumerate(cards):
        x = 0.6 + index * 4.12
        _rect(slide, x, 2.1, 3.84, 4.0, WHITE, LINE, rounded=True)
        _rect(slide, x, 2.1, 3.84, 0.08, accent)
        _text(slide, x + 0.24, 2.32, 3.36, 0.4, title, 18, INK, True)
        _bullets(slide, x + 0.2, 2.9, 3.46, 3.05, bullets, size=12, gap=7)
    _text(slide, 0.6, 6.42, 12.13, 0.35, "从课程知识点到一个可访问的真实产品 —— 这是本次实训最大的收获。", 14, TEAL, True, align=PP_ALIGN.CENTER)
    _footer(slide, 13)
    _notes(
        slide,
        "【9:35–9:55】总结一下，项目完成了从 URL 到数据与图表的完整链路，覆盖了课程中的请求、解析、编码、存储、清洗、分词、四类可视化、Streamlit 交互和云部署；同时通过测试、CLI 和文档形成了可复现的工程交付。"
        "不足主要有三点：只处理静态首屏 HTML、单页即时分析不保留历史、通用正文抽取对非文章型页面效果有限。"
        "后续可以扩展多页采集与队列限速、主题聚类和报告导出，并在合规前提下做缓存与监控。我的汇报到此结束。",
    )


def slide_thanks(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(INK)
    _rect(slide, 0, 0, 0.18, 7.5, TEAL)
    _rect(slide, 0.9, 2.05, 0.08, 2.2, AMBER)
    _text(slide, 1.3, 2.0, 8.2, 0.8, "感谢聆听", 44, PAPER, True)
    _text(slide, 1.3, 3.0, 8.2, 0.5, "敬请各位老师批评指正", 22, "CBD5E1")
    _text(slide, 1.3, 5.55, 8.2, 0.4, "答辩人：[姓名]   学号：[学号]   班级：[班级]", 13, "94A3B8")
    _text(slide, 9.2, 2.3, 3.2, 1.2, "Q & A", 54, AMBER, True, align=PP_ALIGN.RIGHT)
    _text(slide, 8.0, 6.75, 4.6, 0.3, "WebLens · 网页内容采集与可视化分析平台", 10, "94A3B8", align=PP_ALIGN.RIGHT)
    _notes(slide, "【9:55–10:00】我的汇报到这里结束，感谢各位老师聆听，欢迎批评指正与提问。")


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "WebLens 网页内容采集与可视化分析平台 · 终期答辩"
    prs.core_properties.subject = "软件系统开发实训"

    slide_cover(prs)
    slide_agenda(prs)
    slide_background(prs)
    slide_dataflow(prs)
    slide_architecture(prs)
    slide_demo_overview(prs)
    slide_demo_more(prs)
    slide_core_fetch(prs)
    slide_core_clean(prs)
    slide_core_charts(prs)
    slide_testing(prs)
    slide_deploy(prs)
    slide_summary(prs)
    slide_thanks(prs)

    for slide_index, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            right = shape.left + shape.width
            bottom = shape.top + shape.height
            if shape.left < 0 or shape.top < 0 or right > prs.slide_width + 10000 or bottom > prs.slide_height + 10000:
                raise ValueError(f"第 {slide_index} 页元素超出画布：{shape.name}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT_PATH)
    print(f"saved {OUT_PATH} with {len(prs.slides)} slides")


if __name__ == "__main__":
    main()
```
Run:
```bash
.venv/Scripts/python.exe scripts/build_slides.py
.venv/Scripts/python.exe - <<'PY'
from pptx import Presentation
prs = Presentation("docs/终期答辩.pptx")
print("slides:", len(prs.slides))
for i, slide in enumerate(prs.slides, 1):
    pictures = sum(1 for shape in slide.shapes if shape.shape_type == 13)
    notes = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
    print(i, "pictures:", pictures, "notes:", notes[:42])
    assert notes
assert len(prs.slides) == 14
PY
```
Expected: 14 页；每页有演讲者备注；第 6、7、12 页含真实截图；第 4、5 页含架构/数据流图；第 10 页含表格。若脚本报缺截图，先回到 Task 16/17 补齐真实截图，不得用空白图或占位图替代。
如环境有 LibreOffice（`soffice --headless --convert-to pdf docs/终期答辩.pptx --outdir docs/`）或 PowerPoint COM，将其导出为 PDF/PNG 并逐页检查文字溢出、遮挡与对齐；检查后删除临时 PDF/PNG（不提交）。若两者都不可用，用形状坐标边界检查结果与 python-pptx 文本/图片统计做静态校验，并在最终回复中注明未做自动视觉渲染。

- [ ] **Step 5: 撰写 8–10 分钟答辩讲稿与问答准备**

创建 `docs/答辩讲稿.md`，结构必须包含：
1. **时间分配表**：与 PPT 备注一致的 14 页时间轴（0:00–10:00），标明每段目标页与核心信息。
2. **逐页讲稿正文**：按 PPT 14 页顺序，每页一个小节，正文为可直接朗读的完整口语稿；必须覆盖：开场与项目定位、痛点与目标、8 阶段数据流、四层架构、两项功能演示页（6 标签页、瀑布图、词云、Seaborn 三图、Timeline 四主题、离线 HTML 与下载、移动端）、安全抓取与编码链、解析/清洗/词频漏斗（解释为何数字保留在 clean_text 而在词元阶段过滤）、四类可视化引擎、真实测试结果（引用 `docs/evidence/` 的真实统计，不编造数字）、部署流程与公开链接（引用 `docs/evidence/cloud-health.txt`）、成果/不足/展望、致谢。
3. **问答准备**（不占上台时间）：至少 12 个问题及简洁回答，必须包含：
   - 为什么选择 Streamlit，而不是 Django/Flask？
   - 为什么不用 Scrapy？队列限速和合规如何考虑？
   - 如何防止 SSRF？DNS rebinding 与重定向怎么处理？
   - 为什么手动处理重定向？
   - 编码识别为什么是这个顺序？chardet 不准怎么办？
   - `clean_text` 为什么保留数字？瀑布图如何保证中间柱从正确位置开始？
   - 为什么用 `histplot` 而不是 `distplot`？Pearson 相关系数能说明因果吗？
   - 词云与 Pyecharts 为什么内联脚本？`render()` 与离线导出如何配合？
   - 默认测试如何做到不联网？真实网络测试失败怎么办？
   - 如何防止抓取文本造成 XSS？
   - 云端部署遇到过什么问题？`packages.txt` 解决了什么？
   - 系统有哪些局限，如何扩展到多页或 JS 页面？
   - 数据采集的版权、robots 与隐私边界如何把握？
   每个回答 2–4 句，给出代码/设计依据，不夸大。

**长度与验证**：
```bash
.venv/Scripts/python.exe - <<'PY'
import re
from pathlib import Path
text = Path("docs/答辩讲稿.md").read_text(encoding="utf-8")
main_part = text.split("## 问答准备")[0] if "## 问答准备" in text else text
chars = len(re.sub(r"\s+", "", main_part))
print("主稿非空白字符数:", chars)
print("按 240–260 字/分钟估算:", round(chars / 260, 1), "–", round(chars / 240, 1), "分钟")
assert 2000 <= chars <= 2900
PY
```
Expected: 主稿非空白字符数在 2000–2900 之间，估算时长 8–10 分钟；若超过 2900 或低于 2000，删减/补充后重新检查。讲稿引用的 URL、测试统计必须与证据文件一致。

- [ ] **Step 6: 在 README 中补充文档与答辩材料入口**

在 `README.md` 末尾追加（使用实际文件名，不新增占位符）：
```markdown
## 文档与答辩材料

- 课程设计报告：`docs/课程设计报告.docx`
- 终期答辩 PPT：`docs/终期答辩.pptx`
- 答辩讲稿与问答准备：`docs/答辩讲稿.md`
- 部署记录：`docs/deployment-notes.md`
- 测试与分析证据：`docs/evidence/`
- 架构图与数据流图：`docs/diagrams/`
```

- [ ] **Step 7: 最终全量验收**

1. 运行全部自动化测试与编译检查：
   ```bash
   .venv/Scripts/python.exe -m pytest -q
   .venv/Scripts/python.exe -m compileall -q app.py webinsight scripts
   ```
   Expected: 全部非 live 测试 PASS；compileall 无输出错误。
2. 核对交付物存在且非空：
   ```bash
   .venv/Scripts/python.exe - <<'PY'
   from pathlib import Path
   targets = [
       "app.py", "requirements.txt", "packages.txt", "README.md",
       "docs/课程设计报告.docx", "docs/终期答辩.pptx", "docs/答辩讲稿.md",
       "docs/deployment-notes.md", "docs/evidence/pytest.txt", "docs/evidence/live-test.txt",
       "docs/evidence/cloud-health.txt", "docs/evidence/sample_analysis.json", "docs/evidence/live_analysis.json",
       "docs/diagrams/architecture.png", "docs/diagrams/data_flow.png",
       "docs/screenshots/cloud_overview.png", "docs/screenshots/cloud_dynamic.png",
   ]
   for name in targets:
       path = Path(name)
       assert path.exists() and path.stat().st_size > 0, name
       print(f"OK  {name}  {path.stat().st_size} bytes")
   PY
   ```
3. 再次验证公开链接、仓库与云端运行状态：
   ```bash
   APP_URL="https://<从 docs/evidence/cloud-health.txt 读取的实际地址>"
   git status --short
   gh repo view --json url,visibility,defaultBranchRef
   curl -sS --max-time 90 "$APP_URL/_stcore/health"
   ```
   Expected: 工作区干净（除待提交文档变更外）；仓库 `PUBLIC`；健康检查返回 `ok`。然后用浏览器打开公开应用，复查首页与离线样例至少 1 次（云端重建后回归）。
4. 人工检查交付文档：
   - 报告：封面占位符正确；5 章齐全；目录可更新；表格/图片不溢出；真实 URL、统计与截图一致。
   - PPT：14 页顺序正确；每页备注存在；第 6/7/12 页截图清晰可读；第 4/5 页图无乱码；无文字遮挡/出界。
   - 讲稿：时长估算 8–10 分钟；数字与证据一致；问答准备 ≥ 12 题。
   - README：在线体验链接可点击，本地运行命令与测试命令可复现。

- [ ] **Step 8: 提交并推送最终交付物**

```bash
git add README.md scripts/build_diagrams.py scripts/build_slides.py docs/课程设计报告.docx docs/终期答辩.pptx docs/答辩讲稿.md docs/diagrams docs/evidence docs/deployment-notes.md
git status --short
git commit -m "docs: 添加课程设计报告、答辩 PPT、讲稿与最终验收证据

Co-Authored-By: Claude Code <noreply@anthropic.com>"
git push origin main
```
推送后等待 Streamlit Cloud 自动重建完成，最后再执行一次：
```bash
curl -sS --max-time 90 "$APP_URL/_stcore/health"
git status --short
```
Expected: 健康检查返回 `ok`，工作区干净，远端 main 与本地一致。交付完成时向用户如实汇报：公开仓库 URL、公开应用 URL、报告/PPT/讲稿路径、测试实际通过数量、云端验收结果、封面占位符需要替换的字段，以及任何未自动完成的视觉检查或外部依赖情况（如 live 测试或浏览器验收受阻）。
