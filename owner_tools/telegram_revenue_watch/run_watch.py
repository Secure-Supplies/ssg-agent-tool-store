"""Run the Telegram revenue watch once and print a plain report.

Environment (never put these in a file or git):
  SUPABASE_PROJECT_REF   exact Supabase project reference
  TG_BRIEF_KEY           dedicated read-only brief key; keep it in macOS Keychain

This runner calls only the tg-brief Edge Function. It does not call Telegram APIs
or perform writes. The endpoint uses a separate key and returns aggregate metrics.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

from .analyze import analyze, spoken_summary

_REF = re.compile(r"^[a-z0-9]{20}$")
_NUMERIC = (
    "products_active", "products_deliverable", "orders_30d",
    "refunds_30d", "stars_30d", "posts_queued",
)
MAX_BYTES = 64 * 1024


class BriefError(Exception):
    """The brief could not be read or did not have the expected shape."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise BriefError("redirect refused")


def project_url(ref: str) -> str:
    if not _REF.fullmatch(ref or ""):
        raise BriefError("bad project reference")
    return f"https://{ref}.supabase.co"


def validate_project_url(url: str) -> str:
    """Accept only the exact HTTPS Supabase project origin, with no path or userinfo."""
    try:
        parsed = urllib.parse.urlsplit(url)
        host = parsed.hostname or ""
        ref = host.removesuffix(".supabase.co")
        valid = (
            parsed.scheme == "https"
            and _REF.fullmatch(ref) is not None
            and parsed.netloc == f"{ref}.supabase.co"
            and parsed.path in ("", "/")
            and not parsed.query
            and not parsed.fragment
        )
    except (TypeError, ValueError):
        valid = False
    if not valid:
        raise BriefError("unsafe project URL")
    return f"https://{ref}.supabase.co"


def validate_brief(data: object) -> dict:
    if not isinstance(data, dict):
        raise BriefError("response is not an object")
    for key in _NUMERIC:
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise BriefError(f"field {key} missing or invalid")
    members = data.get("members_latest")
    if not isinstance(members, dict) or not all(
        isinstance(value, int) and not isinstance(value, bool) and value >= 0
        for value in members.values()
    ):
        raise BriefError("members_latest invalid")
    last_post = data.get("last_post_at")
    if last_post is not None and not isinstance(last_post, str):
        raise BriefError("last_post_at invalid")
    return data


def fetch_brief(url: str, key: str, timeout: int = 15, opener=None) -> dict:
    origin = validate_project_url(url)
    if not isinstance(key, str) or len(key) < 32 or len(key) > 200:
        raise BriefError("brief key missing or invalid")
    request = urllib.request.Request(
        origin + "/functions/v1/tg-brief",
        data=b"{}",
        method="POST",
        headers={"x-brief-key": key, "content-type": "application/json"},
    )
    opener = opener or urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(MAX_BYTES + 1)
    except BriefError:
        raise
    except OSError as exc:
        raise BriefError("network error") from exc
    if len(raw) > MAX_BYTES:
        raise BriefError("response too large")
    try:
        return validate_brief(json.loads(raw.decode("utf-8")))
    except (ValueError, UnicodeDecodeError) as exc:
        raise BriefError("response is not valid JSON") from exc


def main() -> int:
    key = os.environ.get("TG_BRIEF_KEY", "")
    try:
        url = project_url(os.environ.get("SUPABASE_PROJECT_REF", ""))
        if len(key) < 32:
            raise BriefError("brief key missing or invalid")
    except BriefError:
        print("Set SUPABASE_PROJECT_REF and TG_BRIEF_KEY in your environment.")
        return 2
    try:
        brief = fetch_brief(url, key)
    except (urllib.error.URLError, BriefError, TimeoutError, OSError) as exc:
        print(f"Could not read the brief ({type(exc).__name__}). Data is unknown.")
        return 1
    findings = analyze(brief)
    for finding in findings:
        print(f"[{finding['level'].upper()}] {finding['text']}")
    print(spoken_summary(findings))
    return 0


if __name__ == "__main__":
    sys.exit(main())
