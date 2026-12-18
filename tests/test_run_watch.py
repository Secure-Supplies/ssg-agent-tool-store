import json, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from owner_tools.telegram_revenue_watch import run_watch

BRIEF = {"products_active": 0, "products_deliverable": 0, "orders_30d": 0, "refunds_30d": 0, "stars_30d": 0,
         "posts_queued": 16, "last_post_at": "2999-01-01T00:00:00+00:00", "members_latest": {"a": 5, "b": 6}}


class H(BaseHTTPRequestHandler):
    seen = {}
    def do_POST(self):
        H.seen["path"] = self.path
        H.seen["auth"] = self.headers.get("authorization")
        body = json.dumps(BRIEF).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a): pass


def test_fetch_brief_calls_rpc_with_key():
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    out = run_watch.fetch_brief(f"http://127.0.0.1:{srv.server_port}", "k")
    srv.shutdown()
    assert out["posts_queued"] == 16
    assert H.seen["path"] == "/rest/v1/rpc/tg_revenue_brief" and H.seen["auth"] == "Bearer k"


def test_main_requires_env(monkeypatch, capsys):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    assert run_watch.main() == 2
    assert "Set SUPABASE_URL" in capsys.readouterr().out


def test_main_rejects_non_https(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "http://example.com")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "k")
    assert run_watch.main() == 2


def test_main_reports_and_never_prints_key(monkeypatch, capsys):
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "SECRETKEY123")
    monkeypatch.setattr(run_watch, "fetch_brief", lambda u, k: BRIEF)
    assert run_watch.main() == 0
    out = capsys.readouterr().out
    assert "[BLOCKER]" in out and "Mr Donatelli" in out and "SECRETKEY123" not in out


def test_main_handles_network_error(monkeypatch, capsys):
    import urllib.error
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "k")
    def boom(u, k): raise urllib.error.URLError("down")
    monkeypatch.setattr(run_watch, "fetch_brief", boom)
    assert run_watch.main() == 1
    assert "unknown" in capsys.readouterr().out
