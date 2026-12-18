from datetime import datetime, timedelta, timezone

from owner_tools.telegram_revenue_watch.analyze import analyze, spoken_summary

NOW = datetime(2026, 12, 18, 0, 0, tzinfo=timezone.utc)


def brief(**kw):
    base = {
        "products_active": 5, "products_deliverable": 5, "orders_30d": 3, "refunds_30d": 0,
        "stars_30d": 150, "posts_queued": 6, "members_latest": {"a": 40, "b": 30},
        "last_post_at": (NOW - timedelta(days=1)).isoformat(),
    }
    base.update(kw)
    return base


def codes(b):
    return [finding["code"] for finding in analyze(b, NOW)]


def test_healthy_brief_has_no_findings():
    assert analyze(brief(), NOW) == []
    assert "clear" in spoken_summary([])


def test_zero_products_is_blocker_and_zero_is_not_missing():
    b = brief(products_active=0, products_deliverable=0, orders_30d=0, stars_30d=0,
              posts_queued=16, members_latest={"a": 5, "b": 6})
    c = codes(b)
    assert c[0] == "no-active-products"
    assert "audience-small" in c and "no-stars" in c


def test_missing_files_is_blocker():
    assert codes(brief(products_deliverable=3))[0] == "missing-files"


def test_queue_stale_and_refunds():
    b = brief(posts_queued=1, last_post_at=(NOW - timedelta(days=9)).isoformat(),
              orders_30d=2, refunds_30d=2)
    c = codes(b)
    assert {"queue-low", "posting-stale", "high-refunds"} <= set(c)


def test_never_posted_is_reported_without_inventing_timestamp():
    assert "posting-never-recorded" in codes(brief(last_post_at=None))


def test_sorted_by_severity():
    b = brief(products_active=0, products_deliverable=0, stars_30d=0, posts_queued=0)
    levels = [finding["level"] for finding in analyze(b, NOW)]
    assert levels == sorted(levels, key={"blocker": 0, "warning": 1, "info": 2}.get)


def test_summary_leads_with_blocker():
    summary = spoken_summary(analyze(brief(products_active=0, products_deliverable=0), NOW))
    assert summary.startswith("Mr Donatelli") and "No product is active" in summary


def test_missing_metrics_are_unknown_not_zero():
    findings = analyze({}, NOW)
    found = {finding["code"] for finding in findings}
    assert "products-unknown" in found
    assert "queue-unknown" in found
    assert "audience-unknown" in found
    assert "stars-unknown" in found
    assert "no-active-products" not in found
    assert "no-stars" not in found
