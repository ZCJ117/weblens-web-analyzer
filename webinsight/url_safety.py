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

    try:
        parsed = urlsplit(candidate)
    except ValueError as exc:
        raise InvalidURLError("网址格式无效", "请检查网址中的方括号与主机格式") from exc
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise InvalidURLError("仅支持 http 或 https 网页地址", "请检查网址是否以 http:// 或 https:// 开头")
    if parsed.username is not None or parsed.password is not None:
        raise BlockedURLError("网址中不能包含用户名或密码", "请只粘贴公开网页地址")
    if "%" in parsed.netloc:
        raise BlockedURLError("网址主机格式不受支持", "请使用普通的域名或 IP 地址")

    try:
        raw_host = parsed.hostname
    except ValueError as exc:
        raise InvalidURLError("网址格式无效", "请检查网址中的方括号与主机格式") from exc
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
