import json
from unittest.mock import MagicMock, patch

import pytest

from owner_tools.telegram_revenue_watch.run_watch import (
    BriefError, fetch_brief, project_url, validate_project_url,
)

PROJECT_REF = "zezunlbiyxstyyvzfecu"
GOOD_URL = f"https://{PROJECT_REF}.supabase.co"
GOOD_KEY = "unit-test-key-that-is-not-a-real-credential-123456"


@pytest.mark.parametrize("url", [
    "http://abcdefghijklmnopqrst.supabase.co",
    "https://evil.example",
    "https://abcdefghijklmnopqrst.supabase.co.evil.example",
    "https://user:pass@abcdefghijklmnopqrst.supabase.co",
    "https://abcdefghijklmnopqrst.supabase.co:8443",
    "https://abcdefghijklmnopqrst.supabase.co/path",
    "https://abcdefghijklmnopqrst.supabase.co/?x=1",
    "https://abcdefghijklmnopqrst.supabase.co/#fragment",
])
def test_rejects_unsafe_project_urls(url):
    with pytest.raises(BriefError):
        validate_project_url(url)


def test_accepts_exact_supabase_project_host():
    assert validate_project_url(GOOD_URL) == GOOD_URL
    assert project_url(PROJECT_REF) == GOOD_URL


def test_rejects_invalid_project_reference():
    with pytest.raises(BriefError):
        project_url("not-a-project-ref")


def test_fetch_brief_calls_only_dedicated_edge_function():
    payload = {
        "products_active": 1, "products_deliverable": 1, "orders_30d": 0,
        "refunds_30d": 0, "stars_30d": 0, "posts_queued": 2,
        "members_latest": {}, "last_post_at": None,
    }
    response = MagicMock()
    response.read.return_value = json.dumps(payload).encode()
    response.__enter__.return_value = response
    with patch("owner_tools.telegram_revenue_watch.run_watch.urllib.request.build_opener") as build:
        opener = build.return_value
        opener.open.return_value = response
        assert fetch_brief(GOOD_URL, GOOD_KEY) == payload
        request = opener.open.call_args.args[0]
        assert request.full_url == GOOD_URL + "/functions/v1/tg-brief"
        assert request.get_header("X-brief-key") == GOOD_KEY
        assert request.get_header("Authorization") is None


def test_rejects_short_key_before_network():
    with pytest.raises(BriefError):
        fetch_brief(GOOD_URL, "short")


def test_rejects_non_object_json_response():
    response = MagicMock()
    response.read.return_value = b"[]"
    response.__enter__.return_value = response
    with patch("owner_tools.telegram_revenue_watch.run_watch.urllib.request.build_opener") as build:
        build.return_value.open.return_value = response
        with pytest.raises(BriefError):
            fetch_brief(GOOD_URL, GOOD_KEY)


def test_rejects_oversized_response():
    response = MagicMock()
    response.read.return_value = b"x" * (64 * 1024 + 1)
    response.__enter__.return_value = response
    with patch("owner_tools.telegram_revenue_watch.run_watch.urllib.request.build_opener") as build:
        build.return_value.open.return_value = response
        with pytest.raises(BriefError):
            fetch_brief(GOOD_URL, GOOD_KEY)
