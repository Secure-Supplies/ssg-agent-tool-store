"""Run the Secure Supplies Telegram revenue watch once.

Credentials are read from process environment and never printed:
  SUPABASE_URL
  SUPABASE_SERVICE_ROLE_KEY

SECURITY: service_role is a privileged Supabase credential. This script only
calls tg_revenue_brief(), but the credential itself is NOT read-only.
Prefer a dedicated least-privilege database identity before production use.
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

MAX_RESPONSE_BYTES = 1_000_000
PROJECT_REF_RE = re.compile(r"^[a-z0-9]{20}$")


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, "Redirect refused", headers, fp)


def validate_project_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or not parsed.hostname.endswith(".supabase.co")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 443)
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("SUPABASE_URL must be the HTTPS URL of a Supabase project")
    project_ref = parsed.hostname[:-len(".supabase.co")]
    if not PROJECT_REF_RE.fullmatch(project_ref):
        raise ValueError("SUPABASE_URL has an invalid Supabase project reference")
    return f"https://{parsed.hostname}"


def fetch_brief(url: str, key: str, timeout: int = 15) -> dict:
    base_url = validate_project_url(url)
    if not key or "\n" in key or "\r" in key:
        raise ValueError("Supabase credential is missing or malformed")
    req = urllib.request.Request(
        base_url + "/rest/v1/rpc/tg_revenue_brief",
        data=b"{}",
        method="POST",
        headers={
            "apikey": key,
            "authorization": f"Bearer {key}",
            "content-type": "application/json",
            "accept": "application/json",
        },
    )
    opener = urllib.request.build_opener(NoRedirectHandler)
    with opener.open(req, timeout=timeout) as resp:
        body = resp.read(MAX_RESPONSE_BYTES + 1)
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError("Supabase response exceeded the 1 MB safety limit")
    result = json.loads(body.decode("utf-8"))
    if not isinstance(result, dict):
        raise ValueError("Supabase returned an unexpected response shape")
    return result


def main() -> int:
    url = os.environ.get("SUPABASE_URL", "")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
    try:
        brief = fetch_brief(url, key)
    except (urllib.error.URLError, ValueError, TimeoutError, OSError) as exc:
        # Deliberately omit exception text: HTTP errors may contain request details.
        print(f"Could not read the Telegram revenue brief ({type(exc).__name__}). Data is unknown.")
        return 1
    findings = analyze(brief)
    for finding in findings:
        print(f"[{finding['level'].upper()}] {finding['text']}")
    print(spoken_summary(findings))
    return 0


if __name__ == "__main__":
    sys.exit(main())
