import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from backend.workforce_query_ledger import decide_trend_query, ensure_schema

NOW = datetime(2026, 12, 7, 18, 0, tzinfo=timezone.utc)


def db():
    connection = sqlite3.connect(":memory:")
    ensure_schema(connection)
    return connection


def test_canonical_query_is_allowed_once_then_denied_as_repeat():
    connection = db()
    kwargs = dict(venue_id="fictional-a", actor_id="manager-1",
                  metric_key="scheduled_headcount", period_key="current_week", now=NOW)
    assert decide_trend_query(connection, **kwargs) == "allowed"
    assert decide_trend_query(connection, **kwargs) == "denied_overlap"


def test_venue_and_actor_ledgers_are_isolated():
    connection = db()
    base = dict(metric_key="scheduled_headcount", period_key="current_week", now=NOW)
    assert decide_trend_query(connection, venue_id="a", actor_id="m", **base) == "allowed"
    assert decide_trend_query(connection, venue_id="b", actor_id="m", **base) == "allowed"
    assert decide_trend_query(connection, venue_id="a", actor_id="n", **base) == "allowed"


def test_daily_budget_counts_queries_for_same_metric():
    connection = db()
    for period in ("current_week", "previous_week"):
        assert decide_trend_query(connection, venue_id="a", actor_id="m",
            metric_key="scheduled_headcount", period_key=period,
            now=NOW, daily_budget=2) == "allowed"
    assert decide_trend_query(connection, venue_id="a", actor_id="m",
        metric_key="scheduled_headcount", period_key="current_month",
        now=NOW, daily_budget=2) == "denied_budget"


def test_rejects_untrusted_or_noncanonical_inputs_without_ledger_write():
    connection = db()
    with pytest.raises(ValueError):
        decide_trend_query(connection, venue_id="", actor_id="m",
            metric_key="x", period_key="current_week", now=NOW)
    with pytest.raises(ValueError):
        decide_trend_query(connection, venue_id="a", actor_id="m",
            metric_key="x", period_key="arbitrary_dates", now=NOW)
    assert connection.execute(
        "SELECT COUNT(*) FROM workforce_analytics_query_ledger"
    ).fetchone()[0] == 0


def test_naive_clock_rejected():
    with pytest.raises(ValueError):
        decide_trend_query(db(), venue_id="a", actor_id="m", metric_key="x",
            period_key="current_week", now=datetime(2026, 12, 7, 18))



def test_expired_allowed_duplicate_does_not_block_requery_and_history_is_retained():
    connection = db()
    connection.execute("""
        INSERT INTO workforce_analytics_query_ledger
        (venue_id, actor_id, metric_key, period_key, policy_version,
         decision, requested_at, expires_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, ("fictional-a", "manager-1", "scheduled_headcount", "current_week",
          "workforce-query-v1", "allowed",
          (NOW - timedelta(days=40)).isoformat(),
          (NOW - timedelta(days=10)).isoformat()))
    connection.commit()

    kwargs = dict(venue_id="fictional-a", actor_id="manager-1",
                  metric_key="scheduled_headcount", period_key="current_week", now=NOW)
    assert decide_trend_query(connection, **kwargs) == "allowed"
    assert decide_trend_query(connection, **kwargs) == "denied_overlap"
    retained = connection.execute("""
        SELECT COUNT(*) FROM workforce_analytics_query_ledger
        WHERE venue_id='fictional-a' AND actor_id='manager-1'
          AND metric_key='scheduled_headcount' AND period_key='current_week'
    """).fetchone()[0]
    assert retained == 2


def test_expired_rows_are_not_silently_deleted_by_dashboard_query():
    connection = db()
    ensure_schema(connection)
    connection.execute("""
        INSERT INTO workforce_analytics_query_ledger
        (venue_id, actor_id, metric_key, period_key, policy_version,
         decision, requested_at, expires_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, ("fictional-a", "manager-1", "old_metric", "previous_week",
          "workforce-query-v1", "allowed",
          (NOW - timedelta(days=40)).isoformat(),
          (NOW - timedelta(days=10)).isoformat()))
    connection.commit()

    assert decide_trend_query(
        connection, venue_id="fictional-a", actor_id="manager-1",
        metric_key="new_metric", period_key="current_week", now=NOW,
    ) == "allowed"
    retained = connection.execute("""
        SELECT COUNT(*) FROM workforce_analytics_query_ledger
        WHERE metric_key='old_metric'
    """).fetchone()[0]
    assert retained == 1
