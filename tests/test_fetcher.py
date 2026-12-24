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
            raise self.fail_first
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
