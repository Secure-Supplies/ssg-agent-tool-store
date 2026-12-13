"""Eight read-only tools. No API keys."""
import hashlib
import html
import json
import math
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from xml.etree import ElementTree as ET
from xml.parsers import expat

from src.server.guardrails import enforce_rate_limit, redact_secrets, safe_fetch

ATOM = {"a": "http://www.w3.org/2005/Atom"}
TRACKING = ("utm_", "fbclid", "gclid", "mc_cid", "mc_eid", "igshid")


def tool_extract_url_metadata(url: str) -> dict[str, Any]:
    """Fetch a public webpage and return its title, meta description and H1 headings."""
    enforce_rate_limit("url_metadata")
    raw = safe_fetch(url, 250_000).decode("utf-8", errors="replace")
    title = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
    desc = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=(["\'])(.*?)\1', raw, re.I | re.S)
    h1 = [re.sub(r"<[^>]+>", "", h).strip() for h in re.findall(r"<h1[^>]*>(.*?)</h1>", raw, re.I | re.S)[:5]]
    return {
        "url": url.strip(),
        "title": html.unescape(title.group(1).strip()) if title else "",
        "description": html.unescape(desc.group(2).strip()) if desc else "",
        "h1": [html.unescape(h) for h in h1 if h],
    }


def tool_clean_and_chunk_text(text: str, chunk_size: int = 1200, overlap: int = 150) -> dict[str, Any]:
    """Normalize whitespace, redact likely secrets and split text into overlapping chunks."""
    if not 100 <= chunk_size <= 16000:
        raise ValueError("chunk_size must be between 100 and 16000.")
    if not 0 <= overlap <= chunk_size // 2:
        raise ValueError("overlap must be between 0 and half of chunk_size.")
    cleaned = redact_secrets(re.sub(r"\s+", " ", text[:500_000]).strip())
    chunks = []
    for start in range(0, len(cleaned), chunk_size - overlap):
        piece = cleaned[start:start + chunk_size]
        chunks.append({"index": len(chunks), "char_count": len(piece), "text": piece})
        if start + chunk_size >= len(cleaned):
            break
    return {"total_chunks": len(chunks), "chunks": chunks}


def tool_validate_and_format_json(raw_json: str, required_keys: list[str] | None = None) -> dict[str, Any]:
    """Check JSON syntax and required top-level keys; return sorted, indented JSON."""
    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        return {"valid": False, "error": f"Line {exc.lineno}, Col {exc.colno}: {exc.msg}"}
    keys = parsed if isinstance(parsed, dict) else {}
    missing = [k for k in required_keys or [] if k not in keys]
    return {
        "valid": not missing,
        "type": type(parsed).__name__,
        "missing_keys": missing,
        "canonical_json": json.dumps(parsed, indent=2, sort_keys=True),
    }


def _reject_dtd(data: bytes) -> None:
    def refuse(*_args):
        raise ValueError("Feeds containing a DTD are not accepted.")

    parser = expat.ParserCreate()
    parser.StartDoctypeDeclHandler = refuse
    parser.Parse(data, True)


def parse_feed(data: bytes, max_items: int) -> list[dict[str, str]]:
    _reject_dtd(data)
    root = ET.fromstring(data)
    items = [
        {
            "title": (i.findtext("title") or "").strip(),
            "link": (i.findtext("link") or "").strip(),
            "published": (i.findtext("pubDate") or "").strip(),
        }
        for i in root.findall(".//item")[:max_items]
    ]
    if items:
        return items
    for entry in root.findall(".//a:entry", ATOM)[:max_items]:
        link = entry.find("a:link", ATOM)
        items.append({
            "title": entry.findtext("a:title", "", ATOM).strip(),
            "link": link.get("href", "") if link is not None else "",
            "published": entry.findtext("a:updated", "", ATOM).strip(),
        })
    return items


def tool_parse_public_rss_feed(feed_url: str, max_items: int = 10) -> dict[str, Any]:
    """Read a public RSS 2.0 or Atom feed into structured items."""
    enforce_rate_limit("rss_feed")
    items = parse_feed(safe_fetch(feed_url, 500_000), max(1, min(max_items, 25)))
    return {"feed_url": feed_url.strip(), "count": len(items), "items": items}


def tool_clean_tracking_url(url: str, affiliate_ref: str = "") -> dict[str, str]:
    """Strip tracking parameters; optionally set your own ref parameter (an existing ref is kept otherwise)."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Invalid http/https URL.")
    params = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True)
              if not k.lower().startswith(TRACKING)]
    ref = re.sub(r"[^A-Za-z0-9_-]", "", affiliate_ref)[:40]
    if ref:
        params = [(k, v) for k, v in params if k != "ref"] + [("ref", ref)]
    return {"original_url": url.strip(), "clean_url": urlunparse(parsed._replace(query=urlencode(params)))}


def tool_extract_contacts_and_links(text: str) -> dict[str, list[str]]:
    """Extract unique URLs, domains and email addresses from text you supply."""
    urls = sorted(set(re.findall(r"https?://[^\s<>\"')]+", text)))
    emails = sorted(set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)))
    domains = sorted({urlparse(u).netloc.lower() for u in urls})
    return {"urls": urls[:50], "domains": domains[:50], "emails": emails[:50]}


def tool_estimate_tokens_and_cost(text: str, input_price_per_1m: float = 0.0,
                                  output_tokens_est: int = 500,
                                  output_price_per_1m: float = 0.0) -> dict[str, Any]:
    """Rough token count (about 4 characters per token) and cost at the prices you pass in."""
    tokens_in = math.ceil(len(text) / 4)
    tokens_out = max(0, output_tokens_est)
    cost = (tokens_in * max(0.0, input_price_per_1m) + tokens_out * max(0.0, output_price_per_1m)) / 1e6
    return {"char_count": len(text), "estimated_input_tokens": tokens_in,
            "estimated_output_tokens": tokens_out, "estimated_total_usd": round(cost, 6)}


def tool_generate_deterministic_hash(payload: str, algorithm: str = "sha256") -> dict[str, str]:
    """SHA-256 or SHA-512 checksum with a UTC timestamp, for audit logs."""
    algo = algorithm.lower().strip()
    if algo not in {"sha256", "sha512"}:
        raise ValueError("algorithm must be 'sha256' or 'sha512'.")
    return {"algorithm": algo, "digest": hashlib.new(algo, payload.encode()).hexdigest(),
            "utc_timestamp": datetime.now(timezone.utc).isoformat()}


TOOLS = [
    tool_extract_url_metadata, tool_clean_and_chunk_text, tool_validate_and_format_json,
    tool_parse_public_rss_feed, tool_clean_tracking_url, tool_extract_contacts_and_links,
    tool_estimate_tokens_and_cost, tool_generate_deterministic_hash,
]
