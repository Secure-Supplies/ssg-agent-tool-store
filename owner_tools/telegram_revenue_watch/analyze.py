"""Turn the Telegram revenue brief into evidence-based findings.

Missing fields are reported as unknown; they are never silently converted to zero.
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
        value = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _count(brief: dict[str, Any], field: str) -> int | None:
    value = brief.get(field)
    if value is None or isinstance(value, bool):
        return None
    try:
        result = int(value)
        return result if result >= 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def analyze(brief: dict[str, Any], now: datetime | None = None) -> list[dict[str, str]]:
    """Return findings ordered by severity: blocker, warning, info."""
    now = now or datetime.now(timezone.utc)
    out: list[dict[str, str]] = []

    def add(level: str, code: str, text: str) -> None:
        out.append({"level": level, "code": code, "text": text})

    active = _count(brief, "products_active")
    deliverable = _count(brief, "products_deliverable")
    if active is None:
        add("info", "products-unknown", "Product availability is unknown; the brief did not provide a valid active-product count.")
    elif active == 0:
        add("blocker", "no-active-products", "No product is active, so nobody can buy. Owner: review product activation.")
    elif deliverable is None:
        add("info", "deliverables-unknown", "Delivery-file coverage is unknown; the brief did not provide a valid deliverable count.")
    elif deliverable < active:
        add("blocker", "missing-files", "Some active products have no delivery file; a buyer could pay and receive nothing.")

    orders = _count(brief, "orders_30d")
    refunds = _count(brief, "refunds_30d")
    if orders is None or refunds is None:
        add("info", "refund-rate-unknown", "Order and refund counts are incomplete; the recent refund rate is unknown.")
    elif orders + refunds and refunds / (orders + refunds) >= HIGH_REFUND_RATE:
        add("warning", "high-refunds", "Refunds are 20% or more of recent orders. Review products.")

    queued = _count(brief, "posts_queued")
    if queued is None:
        add("info", "queue-unknown", "Approved post queue size is unknown.")
    elif queued < MIN_QUEUED_POSTS:
        add("warning", "queue-low", f"Only {queued} approved posts are queued. Review the content pipeline.")

    if "last_post_at" not in brief:
        add("info", "posting-time-unknown", "Last-post timestamp is missing; posting recency is unknown.")
    elif brief.get("last_post_at") is None:
        add("warning", "posting-never-recorded", "No sent post is recorded in the monitoring data.")
    else:
        last = _parse(brief.get("last_post_at"))
        if last is None:
            add("info", "posting-time-unknown", "Last-post timestamp is invalid; posting recency is unknown.")
        elif now - last > timedelta(days=STALE_POST_DAYS):
            add("warning", "posting-stale", f"No post has been recorded in the last {STALE_POST_DAYS} days.")

    members = brief.get("members_latest")
    if not isinstance(members, dict) or not members:
        add("info", "audience-unknown", "Latest group membership data is unavailable; audience size is unknown.")
    else:
        parsed_members = [_count({"n": value}, "n") for value in members.values()]
        if any(value is None for value in parsed_members):
            add("info", "audience-unknown", "At least one group membership value is invalid; combined audience is unknown.")
        else:
            total = sum(parsed_members)
            if total < SMALL_AUDIENCE:
                add("info", "audience-small", f"Combined recorded audience is {total}. Treat this as an audience-size constraint, not an earnings forecast.")

    stars = _count(brief, "stars_30d")
    if stars is None:
        add("info", "stars-unknown", "Stars revenue for the last 30 days is unknown; no valid Stars total was returned.")
    elif stars == 0:
        add("info", "no-stars", "No Stars were recorded in the last 30 days.")

    order = {"blocker": 0, "warning": 1, "info": 2}
    return sorted(out, key=lambda finding: order[finding["level"]])


def spoken_summary(findings: list[dict[str, str]]) -> str:
    """One short paragraph for the owner. Never claims earnings that do not exist."""
    if not findings:
        return "Mr Donatelli, the available monitoring checks are clear."
    blockers = [finding for finding in findings if finding["level"] == "blocker"]
    lead = blockers[0] if blockers else findings[0]
    return f"Mr Donatelli, {len(findings)} items to note. Most important: {lead['text']}"
