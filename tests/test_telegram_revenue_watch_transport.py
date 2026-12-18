import json
import urllib.error
from unittest.mock import MagicMock, patch

import pytest

from owner_tools.telegram_revenue_watch.run_watch import fetch_brief, validate_project_url


GOOD_URL = "https://abcdefghijklmnopqrst.supabase.co"
GOOD_KEY = "test-secret-never-print"


@pytest.mark.parametrize("url", [
    "http://abcdefghijklmnopqrst.supabase.co",
    "https://evil.example",
    "https://abcdefghijklmnopqrst.supabase.co.evil.example",
    "https://user:pass@abcdefghijklmnopqrst.supabase.co",
    "https://abcdefghijklmnopqrst.supabase.co:8443",
    "https://abcdefghijklmnopqrst.supabase.co/path",
    "https://abcdefghijklmnopqrst.supabase.co/?x=1",
])
def test_rejects_unsafe_project_urls(url):
    with pytest.raises(ValueError):
        validate_project_url(url)


def test_accepts_exact_supabase_project_host():
    assert validate_project_url(GOOD_URL) == GOOD_URL


def test_fetch_brief_posts_only_to_validated_project():
    response = MagicMock()
    response.read.return_value = json.dumps({"products_active": 2}).encode()
    response.__enter__.return_value = response
    with patch("owner_tools.telegram_revenue_watch.run_watch.urllib.request.build_opener") as build:
        opener = build.return_value
        opener.open.return_value = response
        assert fetch_brief(GOOD_URL, GOOD_KEY) == {"products_active": 2}
        request = opener.open.call_args.args[0]
        assert request.full_url == GOOD_URL + "/rest/v1/rpc/tg_revenue_brief"
        assert request.get_header("Authorization") == "Bearer " + GOOD_KEY


def test_rejects_non_object_json_response():
    response = MagicMock()
    response.read.return_value = b"[]"
    response.__enter__.return_value = response
    with patch("owner_tools.telegram_revenue_watch.run_watch.urllib.request.build_opener") as build:
        build.return_value.open.return_value = response
        with pytest.raises(ValueError):
            fetch_brief(GOOD_URL, GOOD_KEY)


def test_rejects_oversized_response():
    response = MagicMock()
    response.read.return_value = b"x" * 1_000_001
    response.__enter__.return_value = response
    with patch("owner_tools.telegram_revenue_watch.run_watch.urllib.request.build_opener") as build:
        build.return_value.open.return_value = response
        with pytest.raises(ValueError):
            fetch_brief(GOOD_URL, GOOD_KEY)
