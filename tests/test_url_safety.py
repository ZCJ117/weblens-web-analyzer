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


@pytest.mark.parametrize("url", ["http://[::1/", "http://[abc]/"])
def test_validate_url_maps_malformed_host_to_invalid_url_error(url):
    with pytest.raises(InvalidURLError):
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
