"""Run the Telegram revenue watch once and print a plain report.

Environment (never put these in a file or in git):
  SUPABASE_PROJECT_REF         the exact project reference; only https://<ref>.supabase.co is allowed
  SUPABASE_SERVICE_ROLE_KEY    server-side key; keep it in the macOS Keychain or shell env
Read-only: it only calls the database function tg_revenue_brief().
Hardening: exact host, https only, redirects refused, response shape checked, key never printed.
Usage: python3 -m owner_tools.telegram_revenue_watch.run_watch
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request

from .analyze import analyze, spoken_summary

_REF = re.compile(r"^[a-z0-9]{10,40}$")
_NUMERIC = ("products_active", "products_deliverable", "orders_30d", "refunds_30d",
            "stars_30d", "posts_queued")
MAX_BYTES = 64 * 1024


class BriefError(Exception):
    """The brief could not be read or did not have the expected shape."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401
        raise BriefError("redirect refused")


def project_url(ref: str) -> str:
    if not _REF.fullmatch(ref or ""):
        raise BriefError("bad project reference")
    return f"https://{ref}.supabase.co"


def validate_brief(data: object) -> dict:
    if not isinstance(data, dict):
        raise BriefError("response is not an object")
    for k in _NUMERIC:
        v = data.get(k)
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise BriefError(f"field {k} missing or invalid")
    members = data.get("members_latest")
    if not isinstance(members, dict) or not all(
        isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in members.values()
    ):
        raise BriefError("members_latest invalid")
    last = data.get("last_post_at")
    if last is not None and not isinstance(last, str):
        raise BriefError("last_post_at invalid")
    return data


def fetch_brief(url: str, key: str, timeout: int = 15, opener=None) -> dict:
    req = urllib.request.Request(
        url.rstrip("/") + "/rest/v1/rpc/tg_revenue_brief",
        data=b"{}",
        method="POST",
        headers={"apikey": key, "authorization": f"Bearer {key}", "content-type": "application/json"},
    )
    opener = opener or urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(req, timeout=timeout) as resp:  # noqa: S310 (host pinned by project_url)
            raw = resp.read(MAX_BYTES + 1)
    except OSError as exc:  # includes URLError, timeouts and connection resets
        raise BriefError("network error") from exc
    if len(raw) > MAX_BYTES:
        raise BriefError("response too large")
    try:
        return validate_brief(json.loads(raw.decode("utf-8")))
    except (ValueError, UnicodeDecodeError) as exc:
        raise BriefError("response is not valid JSON") from exc


def main() -> int:
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    if not key:
        print("Set SUPABASE_PROJECT_REF and SUPABASE_SERVICE_ROLE_KEY in your environment.")
        return 2
    try:
        url = project_url(os.environ.get("SUPABASE_PROJECT_REF", ""))
    except BriefError:
        print("Set SUPABASE_PROJECT_REF and SUPABASE_SERVICE_ROLE_KEY in your environment.")
        return 2
    try:
        brief = fetch_brief(url, key)
    except (urllib.error.URLError, BriefError, TimeoutError, OSError) as exc:
        print(f"Could not read the brief ({type(exc).__name__}). Data is unknown.")
        return 1
    findings = analyze(brief)
    for f in findings:
        print(f"[{f['level'].upper()}] {f['text']}")
    print(spoken_summary(findings))
    return 0


if __name__ == "__main__":
    sys.exit(main())
