"""Telegram revenue watch: turn the bot's read-only brief into plain findings.

Pure function. No network, no secrets, no sending. The brief is the JSON returned by the
database function public.tg_revenue_brief() (see migration.sql), read by the owner's own
runtime with a server-side credential that never lives in this repository.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

MIN_QUEUED_POSTS = 3
STALE_POST_DAYS = 4
SMALL_AUDIENCE = 50
HIGH_REFUND_RATE = 0.2


def _parse(ts: Any) -> datetime | None:
    if not isinstance(ts, str):
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def analyze(brief: dict[str, Any], now: datetime | None = None) -> list[dict[str, str]]:
    """Return findings ordered by severity: blocker, warning, info."""
    now = now or datetime.now(timezone.utc)
    out: list[dict[str, str]] = []

    def add(level: str, code: str, text: str) -> None:
        out.append({"level": level, "code": code, "text": text})

    active = int(brief.get("products_active") or 0)
    deliverable = int(brief.get("products_deliverable") or 0)
    if active == 0:
        add("blocker", "no-active-products",
            "No product is active, so nobody can buy. Owner: upload files, then enable products.")
    elif deliverable < active:
        add("blocker", "missing-files",
            "Some active products have no delivery file; a buyer would pay and receive nothing.")

    orders = int(brief.get("orders_30d") or 0)
    refunds = int(brief.get("refunds_30d") or 0)
    if orders + refunds and refunds / (orders + refunds) >= HIGH_REFUND_RATE:
        add("warning", "high-refunds", "Refunds are 20% or more of recent orders. Review products.")

    queued = int(brief.get("posts_queued") or 0)
    if queued < MIN_QUEUED_POSTS:
        add("warning", "queue-low", f"Only {queued} approved posts are queued. Write more.")
    last = _parse(brief.get("last_post_at"))
    if last is None or now - last > timedelta(days=STALE_POST_DAYS):
        add("warning", "posting-stale", f"No post in the last {STALE_POST_DAYS} days.")

    members = brief.get("members_latest") or {}
    total = sum(int(v or 0) for v in members.values())
    if total < SMALL_AUDIENCE:
        add("info", "audience-small",
            f"Combined audience is {total}. Audience, not tooling, limits income right now.")
    if int(brief.get("stars_30d") or 0) == 0:
        add("info", "no-stars", "No Stars earned in 30 days.")

    order = {"blocker": 0, "warning": 1, "info": 2}
    return sorted(out, key=lambda f: order[f["level"]])


def spoken_summary(findings: list[dict[str, str]]) -> str:
    """One short paragraph for the owner. Never claims earnings that do not exist."""
    if not findings:
        return "Mr Donatelli, the bot checks are clear."
    blockers = [f for f in findings if f["level"] == "blocker"]
    lead = blockers[0] if blockers else findings[0]
    return f"Mr Donatelli, {len(findings)} items to note. Most important: {lead['text']}"
