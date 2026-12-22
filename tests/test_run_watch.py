import json
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from owner_tools.telegram_revenue_watch import run_watch as rw

GOOD = {"products_active": 0, "products_deliverable": 0, "orders_30d": 0, "refunds_30d": 0,
        "stars_30d": 0, "posts_queued": 16, "last_post_at": "2999-01-01T00:00:00+00:00",
        "members_latest": {"a": 5, "b": 6}}


@pytest.fixture
def local_origin(monkeypatch):
    """Let transport tests use a loopback server; URL validation is tested separately."""
    monkeypatch.setattr(rw, "validate_project_url", lambda url: url)


def serve(status=200, body=None, location=None):
    class H(BaseHTTPRequestHandler):
        seen = {}

        def do_POST(self):
            H.seen["path"], H.seen["key"] = self.path, self.headers.get("x-brief-key")
            data = body if body is not None else json.dumps(GOOD).encode()
            self.send_response(status)
            if location:
                self.send_header("location", location)
            self.send_header("content-type", "application/json")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, H, f"http://127.0.0.1:{srv.server_port}"


def test_project_url_exact_host_only():
    assert rw.project_url("abcdefghijklmnopqrst") == "https://abcdefghijklmnopqrst.supabase.co"
    for bad in ("", "evil.com/x", "ABCDEFGHIJ", "a b", "short", "abc.def.ghi.jk"):
        with pytest.raises(rw.BriefError):
            rw.project_url(bad)


def test_fetch_calls_rpc_with_key(local_origin):
    srv, H, url = serve()
    out = rw.fetch_brief(url, "k" * 40)
    srv.shutdown()
    assert out["posts_queued"] == 16
    assert H.seen["path"] == "/functions/v1/tg-brief" and H.seen["key"] == "k" * 40


def test_redirect_is_refused(local_origin):
    srv, _, url = serve(status=302, location="http://127.0.0.1:1/steal")
    with pytest.raises(rw.BriefError):
        rw.fetch_brief(url, "k" * 40)
    srv.shutdown()


@pytest.mark.parametrize(
    "body",
    [b"not json", b"[]", b"{}", json.dumps({**GOOD, "posts_queued": "x"}).encode(),
     json.dumps({**GOOD, "stars_30d": -1}).encode(),
     json.dumps({**GOOD, "members_latest": {"a": "5"}}).encode(),
     b"x" * (rw.MAX_BYTES + 10)],
    ids=["not-json", "list", "empty", "bad-int", "negative", "bad-members", "too-large"],
)
def test_malformed_responses_rejected(local_origin, body):
    srv, _, url = serve(body=body)
    with pytest.raises(rw.BriefError):
        rw.fetch_brief(url, "k" * 40)
    srv.shutdown()


def test_main_requires_env(monkeypatch, capsys):
    monkeypatch.delenv("SUPABASE_PROJECT_REF", raising=False)
    monkeypatch.delenv("TG_BRIEF_KEY", raising=False)
    assert rw.main() == 2
    assert "Set SUPABASE_PROJECT_REF" in capsys.readouterr().out


def test_main_rejects_bad_ref(monkeypatch):
    monkeypatch.setenv("SUPABASE_PROJECT_REF", "evil.com")
    monkeypatch.setenv("TG_BRIEF_KEY", "k" * 40)
    assert rw.main() == 2


def test_main_reports_and_never_prints_key(monkeypatch, capsys):
    monkeypatch.setenv("SUPABASE_PROJECT_REF", "abcdefghijklmnopqrst")
    monkeypatch.setenv("TG_BRIEF_KEY", "SECRETKEY123" + "x" * 30)
    monkeypatch.setattr(rw, "fetch_brief", lambda u, k: GOOD)
    assert rw.main() == 0
    out = capsys.readouterr().out
    assert "[BLOCKER]" in out and "Mr Donatelli" in out and "SECRETKEY123" + "x" * 30 not in out


@pytest.mark.parametrize("exc", [urllib.error.URLError("down"), rw.BriefError("bad"), TimeoutError()])
def test_main_handles_errors_without_leaking(monkeypatch, capsys, exc):
    monkeypatch.setenv("SUPABASE_PROJECT_REF", "abcdefghijklmnopqrst")
    monkeypatch.setenv("TG_BRIEF_KEY", "SECRETKEY123" + "x" * 30)

    def boom(u, k):
        raise exc

    monkeypatch.setattr(rw, "fetch_brief", boom)
    assert rw.main() == 1
    out = capsys.readouterr().out
    assert "unknown" in out and "SECRETKEY123" + "x" * 30 not in out
