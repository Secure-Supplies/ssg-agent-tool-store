import json
from pathlib import Path

import pytest

from src.server import guardrails
from src.tools.external_connectors.fireapi_connector import search_marketplace
from src.tools.native_free import toolkit as t

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("url", [
    "http://127.0.0.1/", "http://10.0.0.1/", "http://169.254.169.254/latest",
    "http://[::1]/", "http://100.64.0.1/", "file:///etc/passwd",
])
def test_private_urls_blocked(url):
    with pytest.raises(ValueError):
        guardrails.validate_public_url(url)


def test_secrets_redacted():
    text = "api_key=abcdefghijklmnop ghp_" + "a" * 36 + " Bearer " + "b" * 30
    out = guardrails.redact_secrets(text)
    assert "abcdefghij" not in out and "ghp_" not in out and "bbbbbbbb" not in out


def test_rate_limit():
    guardrails.enforce_rate_limit("t", max_calls=1)
    with pytest.raises(ValueError):
        guardrails.enforce_rate_limit("t", max_calls=1)


def test_tracking_url():
    out = t.tool_clean_tracking_url("https://x.com/a?utm_source=f&id=1&ref=old#s", "me!")
    assert out["clean_url"] == "https://x.com/a?id=1&ref=me#s"


def test_feeds_and_dtd():
    rss = b"<rss><channel><item><title>A</title></item></channel></rss>"
    assert t.parse_feed(rss, 5)[0]["title"] == "A"
    with pytest.raises(ValueError):
        t.parse_feed(b'<!DOCTYPE r [<!ENTITY a "aaaa">]><r>&a;</r>', 5)


def test_chunk_and_json():
    assert t.tool_clean_and_chunk_text("x" * 250, 100, 20)["total_chunks"] == 3
    assert t.tool_validate_and_format_json("{}", ["id"])["missing_keys"] == ["id"]
    assert t.tool_validate_and_format_json("{")["valid"] is False


def test_connector_without_key(monkeypatch):
    monkeypatch.delenv("FIREAPI_KEY", raising=False)
    assert search_marketplace()["ok"] is False


def test_catalogs_match_tools():
    names = [f.__name__ for f in t.TOOLS]
    manifest = json.loads((ROOT / "src/registry/tool_manifest.json").read_text())
    ard = json.loads((ROOT / ".well-known/ard.json").read_text())
    llms = (ROOT / "llms.txt").read_text()
    assert [x["name"] for x in manifest["tools"]] == names
    assert ard["entries"][0]["capabilities"] == names
    assert all(n in llms for n in names)
