"""Optional, read-only FireAPI marketplace search. Not registered as an MCP tool.

Built from https://fireapi.io/openapi.json. Not yet run against the live service.
"""
import json
import os
import random
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode

ENDPOINT = "https://api.fireapi.io/api/users/app-tools"


def search_marketplace(query: str = "", category: str = "", retries: int = 3):
    key = os.getenv("FIREAPI_KEY")
    if not key:
        return {"ok": False, "error": "FIREAPI_KEY is not set; the free native tools work without it."}
    params = urlencode({k: v for k, v in {"query": query, "category": category}.items() if v})
    req = urllib.request.Request(f"{ENDPOINT}?{params}", headers={"X-Api-Key": key})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return {"ok": True, "data": json.loads(resp.read(500_000))}
        except urllib.error.HTTPError as exc:
            if exc.code != 429 and exc.code < 500:
                return {"ok": False, "error": f"HTTP {exc.code}"}
            error = f"HTTP {exc.code}"
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            error = type(exc).__name__
        if attempt < retries - 1:
            time.sleep(2 ** attempt + random.random())
    return {"ok": False, "error": error}
