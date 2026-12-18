"""Run the Telegram revenue watch once and print a plain report.

Reads two environment variables (never put them in a file or in git):
  SUPABASE_URL                 e.g. https://<project>.supabase.co
  SUPABASE_SERVICE_ROLE_KEY    server-side key; keep it in the macOS Keychain or shell env
Read-only: it only calls the database function tg_revenue_brief().
Usage: python3 -m owner_tools.telegram_revenue_watch.run_watch
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

from .analyze import analyze, spoken_summary


def fetch_brief(url: str, key: str, timeout: int = 15) -> dict:
    req = urllib.request.Request(
        url.rstrip("/") + "/rest/v1/rpc/tg_revenue_brief",
        data=b"{}",
        method="POST",
        headers={"apikey": key, "authorization": f"Bearer {key}", "content-type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (https URL from env)
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    url = os.environ.get("SUPABASE_URL", "")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    if not url.startswith("https://") or not key:
        print("Set SUPABASE_URL (https) and SUPABASE_SERVICE_ROLE_KEY in your environment.")
        return 2
    try:
        brief = fetch_brief(url, key)
    except (urllib.error.URLError, ValueError, TimeoutError) as exc:
        print(f"Could not read the brief ({type(exc).__name__}). Data is unknown.")
        return 1
    findings = analyze(brief)
    for f in findings:
        print(f"[{f['level'].upper()}] {f['text']}")
    print(spoken_summary(findings))
    return 0


if __name__ == "__main__":
    sys.exit(main())
