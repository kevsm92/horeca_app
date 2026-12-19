from datetime import datetime, timezone

from horeca_ops import OperationalStats
from backend.manager_operational_metrics_wsgi import make_app


def _stats(venue_id):
    now = datetime(2026, 12, 3, 15, 0, tzinfo=timezone.utc)
    metric = lambda value: type("M", (), {"value": value, "status": "available", "source": "synthetic", "as_of": now})()
    return OperationalStats(
        venue_id=venue_id,
        generated_at=now,
        actual_clocked_in_staff=metric(1),
        scheduled_staff=metric(2),
        upcoming_shifts=metric(1),
        pending_requests=metric(0),
        accepted_orders=metric(3),
        open_kitchen_tickets=metric(1),
        occupied_tables=metric(1),
        captured_sales_cents=metric(1234),
    )


def _call(app, *, principal, path="/api/v1/manager/operational-metrics", method="GET", query=""):
    captured = {}
    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = headers
    body = b"".join(app({"PATH_INFO": path, "REQUEST_METHOD": method, "QUERY_STRING": query}, start_response))
    return captured["status"], body


def test_wsgi_requires_manager_or_owner_role():
    app = make_app(resolve_session=lambda _: {"authenticated": True, "venue_id": "venue-a", "role": "staff"}, load_metrics=lambda *_: _stats("venue-a"))
    status, body = _call(app, principal=None)
    assert status == "403 Forbidden" and b'"forbidden"' in body


def test_wsgi_uses_server_venue_and_rejects_cross_venue_loader_result():
    app = make_app(resolve_session=lambda _: {"authenticated": True, "venue_id": "venue-a", "role": "manager"}, load_metrics=lambda venue_id, _: _stats("venue-b"))
    status, body = _call(app, principal=None, query="range=day")
    assert status == "503 Service Unavailable" and b'"metrics_unavailable"' in body


def test_wsgi_returns_venue_scoped_metrics_without_client_tenant_parameter():
    seen = []
    def load_metrics(venue_id, range_name):
        seen.append((venue_id, range_name))
        return _stats(venue_id)
    app = make_app(resolve_session=lambda _: {"authenticated": True, "venue_id": "venue-a", "role": "owner"}, load_metrics=load_metrics)
    status, body = _call(app, principal=None, query="range=week")
    assert status == "200 OK"
    assert seen == [("venue-a", "week")]
    assert b'"venue":{"id":"venue-a"}' in body
    assert b'"venue_id"' not in body


def test_wsgi_rejects_unknown_query_fields():
    app = make_app(resolve_session=lambda _: {"authenticated": True, "venue_id": "venue-a", "role": "manager"}, load_metrics=lambda *_: _stats("venue-a"))
    status, body = _call(app, principal=None, query="venue_id=venue-b")
    assert status == "400 Bad Request" and b'"invalid_filter"' in body
