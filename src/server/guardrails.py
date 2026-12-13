"""Secret redaction, rate limiting and SSRF-safe fetching."""
import http.client
import ipaddress
import re
import socket
import time
import urllib.request
from collections import defaultdict
from urllib.parse import urlparse

USER_AGENT = "SSG-AgentToolStore/1.0 (+https://securesupplies.us)"
SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|token|secret|bearer|password)(\s*[:=]\s*|\s+)['\"]?[A-Za-z0-9\-_.]{12,}['\"]?"),
    re.compile(r"\bsk-[A-Za-z0-9\-_]{20,}"),
    re.compile(r"\b(gh[pousr]|github_pat|hf|fire)_[A-Za-z0-9_]{20,}"),
]
_CALLS: dict = defaultdict(list)


def redact_secrets(text: str) -> str:
    for pattern in SECRET_PATTERNS:
        text = pattern.sub("[REDACTED_SECRET]", text)
    return text


def enforce_rate_limit(bucket: str, max_calls: int = 20, window_sec: int = 60) -> None:
    now = time.monotonic()
    recent = [t for t in _CALLS[bucket] if now - t < window_sec]
    if len(recent) >= max_calls:
        raise ValueError(f"Rate limit exceeded ({max_calls} calls/{window_sec}s) for {bucket}.")
    _CALLS[bucket] = recent + [now]


def check_ip(address: str) -> None:
    if not ipaddress.ip_address(address.split("%")[0]).is_global:
        raise ValueError("Blocked non-public IP address.")


def validate_public_url(raw_url: str) -> str:
    url = raw_url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Only public http:// or https:// URLs are allowed.")
    try:
        infos = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve hostname: {parsed.hostname}") from exc
    for info in infos:
        check_ip(info[4][0])
    return url


# The connected peer is checked too, so a DNS answer that changes after validation is still blocked.
class _SafeHTTP(http.client.HTTPConnection):
    def connect(self):
        super().connect()
        check_ip(self.sock.getpeername()[0])


class _SafeHTTPS(http.client.HTTPSConnection):
    def connect(self):
        super().connect()
        check_ip(self.sock.getpeername()[0])


class _HTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_SafeHTTP, req)


class _HTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_SafeHTTPS, req)


class _Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def safe_fetch(url: str, max_bytes: int) -> bytes:
    """GET a public URL directly (environment proxies are ignored)."""
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), _HTTPHandler, _HTTPSHandler, _Redirects
    )
    req = urllib.request.Request(validate_public_url(url), headers={"User-Agent": USER_AGENT})
    with opener.open(req, timeout=8) as resp:
        return resp.read(max_bytes)
