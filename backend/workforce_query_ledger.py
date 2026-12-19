"""Transactional SQLite ledger for workforce trend-query disclosure decisions.

This is a local/offline privacy control, not an HTTP authorization boundary.
Callers must supply venue and actor from an authenticated server context.
No metric values or employee-level data are stored here. Expired metadata is
left for the separately authorised, auditable retention process; a dashboard
query must never perform untracked deletion as a side effect.
"""
from datetime import datetime, timedelta, timezone

POLICY_VERSION = "workforce-query-v1"
CANONICAL_PERIODS = frozenset({"current_week", "previous_week", "current_month", "previous_month"})


def ensure_schema(connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS workforce_analytics_query_ledger (
            id INTEGER PRIMARY KEY,
            venue_id TEXT NOT NULL,
            actor_id TEXT NOT NULL,
            metric_key TEXT NOT NULL,
            period_key TEXT NOT NULL,
            policy_version TEXT NOT NULL,
            decision TEXT NOT NULL CHECK (decision IN (
                'allowed', 'denied_overlap', 'denied_budget',
                'suppressed_small_cohort', 'suppressed_complementary'
            )),
            requested_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            CHECK (length(venue_id) > 0),
            CHECK (length(actor_id) > 0),
            CHECK (length(metric_key) > 0),
            CHECK (length(period_key) > 0),
            CHECK (length(policy_version) > 0)
        )
    """)
    connection.execute("""
        CREATE INDEX IF NOT EXISTS workforce_query_ledger_lookup
        ON workforce_analytics_query_ledger
           (venue_id, actor_id, metric_key, requested_at)
    """)
    connection.execute("""
        CREATE INDEX IF NOT EXISTS workforce_query_ledger_expiry
        ON workforce_analytics_query_ledger (expires_at)
    """)


def decide_trend_query(connection, *, venue_id, actor_id, metric_key, period_key,
                        now=None, retention_days=30, daily_budget=8):
    """Atomically allow a canonical query once, with a per-actor daily budget.

    The caller must apply small-cohort and complementary suppression separately.
    Repeated identical requests are denied; arbitrary periods are never accepted.
    Expired rows are not purged here: deletion requires the distinct retention
    execution boundary, approval, hold checks and append-only audit event.
    """
    for name, value in (("venue_id", venue_id), ("actor_id", actor_id),
                        ("metric_key", metric_key)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} required")
    if period_key not in CANONICAL_PERIODS:
        raise ValueError("non-canonical period")
    if type(retention_days) is not int or retention_days < 1:
        raise ValueError("retention_days must be a positive integer")
    if type(daily_budget) is not int or daily_budget < 1:
        raise ValueError("daily_budget must be a positive integer")
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("aware timestamp required")
    instant = instant.astimezone(timezone.utc)
    stamp = instant.isoformat()
    expiry = (instant + timedelta(days=retention_days)).isoformat()
    connection.execute("BEGIN IMMEDIATE")
    try:
        ensure_schema(connection)
        duplicate = connection.execute("""
            SELECT 1 FROM workforce_analytics_query_ledger
            WHERE venue_id=? AND actor_id=? AND metric_key=? AND period_key=?
              AND decision='allowed'
              AND expires_at > ?
            LIMIT 1
        """, (venue_id, actor_id, metric_key, period_key, stamp)).fetchone()
        count = connection.execute("""
            SELECT COUNT(*) FROM workforce_analytics_query_ledger
            WHERE venue_id=? AND actor_id=? AND metric_key=?
              AND requested_at >= ?
        """, (venue_id, actor_id, metric_key,
              instant.replace(hour=0, minute=0, second=0, microsecond=0).isoformat())).fetchone()[0]
        decision = "denied_overlap" if duplicate else (
            "denied_budget" if count >= daily_budget else "allowed"
        )
        connection.execute("""
            INSERT INTO workforce_analytics_query_ledger
            (venue_id, actor_id, metric_key, period_key, policy_version,
             decision, requested_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (venue_id, actor_id, metric_key, period_key,
              POLICY_VERSION, decision, stamp, expiry))
        connection.commit()
        return decision
    except Exception:
        connection.rollback()
        raise
