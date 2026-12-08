"""Private WSGI adapter for authenticated manager operational metrics.

This module deliberately provides no listener/server. The host must inject a
trusted session resolver and a venue-scoped metrics loader. Client-supplied
venue headers, cookies, or query parameters never select tenant scope.

Safe to exercise offline with synthetic records; do not expose publicly until
the application's session, CSRF/origin, secret, deployment, and integration
gates are independently verified.
"""
from __future__ import annotations

import json
from urllib.parse import parse_qs

from horeca_ops.operational_stats import OperationalStats
from backend.http_security_headers import add_security_headers

_ALLOWED_RANGES = frozenset({"day", "week", "month"})
_OPERATIONAL_METRICS_PERMISSION = "manager:operational_metrics:read"


def _metric_payload(metric):
    return {
        "value": metric.value,
        "status": metric.status,
        "source": metric.source,
        "as_of": metric.as_of.isoformat() if metric.as_of is not None else None,
    }


def _stats_payload(stats: OperationalStats, *, range_name: str, timezone_name: str):
    return {
        "version": "1",
        "venue": {"id": stats.venue_id},
        "range": range_name,
        "timezone": timezone_name,
        "generated_at": stats.generated_at.isoformat(),
        "kpis": {
            "actual_clocked_in_staff": _metric_payload(stats.actual_clocked_in_staff),
            "scheduled_staff": _metric_payload(stats.scheduled_staff),
            "upcoming_shifts": _metric_payload(stats.upcoming_shifts),
            "pending_requests": _metric_payload(stats.pending_requests),
            "accepted_orders": _metric_payload(stats.accepted_orders),
            "open_kitchen_tickets": _metric_payload(stats.open_kitchen_tickets),
            "occupied_tables": _metric_payload(stats.occupied_tables),
            "captured_sales_cents": _metric_payload(stats.captured_sales_cents),
        },
    }


def _has_operational_metrics_permission(principal):
    """Require an explicit least-privilege grant in addition to manager role."""
    permissions = principal.get("permissions")
    if not isinstance(permissions, (list, tuple, set, frozenset)):
        return False
    return _OPERATIONAL_METRICS_PERMISSION in permissions


def make_app(*, resolve_session, load_metrics, timezone_name="Europe/Brussels"):
    """Build a read-only WSGI application.

    resolve_session(environ) must return a trusted dict containing:
    authenticated=True, a server-derived venue_id, role, and explicit
    operational-metrics read permission.
    load_metrics(venue_id, range_name) must load only authoritative data
    for that venue; it must not use browser-supplied tenant identifiers.
    """

    def app(environ, start_response):
        def respond(status, payload):
            body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
            start_response(
                status,
                [
                    ("Content-Type", "application/json; charset=utf-8"),
                    ("Content-Length", str(len(body))),
                    ("Cache-Control", "no-store"),
                    *add_security_headers([]),
                ],
            )
            return [body]

        if environ.get("PATH_INFO") != "/api/v1/manager/operational-metrics":
            return respond("404 Not Found", {"error": "not_found"})
        if environ.get("REQUEST_METHOD") != "GET":
            return respond("405 Method Not Allowed", {"error": "method_not_allowed"})

        try:
            principal = resolve_session(environ)
        except Exception:
            return respond("503 Service Unavailable", {"error": "session_unavailable"})

        if not isinstance(principal, dict) or principal.get("authenticated") is not True:
            return respond("401 Unauthorized", {"error": "unauthorized"})
        if principal.get("role") not in ("manager", "owner"):
            return respond("403 Forbidden", {"error": "forbidden"})
        if not _has_operational_metrics_permission(principal):
            return respond("403 Forbidden", {"error": "forbidden"})

        venue_id = principal.get("venue_id")
        if not isinstance(venue_id, str) or not venue_id.strip():
            return respond("401 Unauthorized", {"error": "trusted_venue_required"})

        try:
            query = parse_qs(
                environ.get("QUERY_STRING", ""),
                keep_blank_values=True,
                strict_parsing=False,
                max_num_fields=4,
            )
        except (TypeError, ValueError):
            return respond("400 Bad Request", {"error": "invalid_filter"})

        if set(query) - {"range"} or any(len(values) != 1 for values in query.values()):
            return respond("400 Bad Request", {"error": "invalid_filter"})
        range_name = query.get("range", ["day"])[0]
        if range_name not in _ALLOWED_RANGES:
            return respond("400 Bad Request", {"error": "invalid_range"})

        try:
            stats = load_metrics(venue_id, range_name)
            if not isinstance(stats, OperationalStats):
                raise TypeError("metrics loader returned invalid type")
            if stats.venue_id != venue_id:
                raise ValueError("cross-venue metrics")
        except PermissionError:
            return respond("403 Forbidden", {"error": "forbidden"})
        except (TypeError, ValueError):
            return respond("503 Service Unavailable", {"error": "metrics_unavailable"})
        except Exception:
            # Do not leak provider details or turn unexpected storage failures
            # into an unhandled WSGI exception or partial KPI response.
            return respond("503 Service Unavailable", {"error": "metrics_unavailable"})

        return respond(
            "200 OK",
            _stats_payload(stats, range_name=range_name, timezone_name=timezone_name),
        )

    return app
