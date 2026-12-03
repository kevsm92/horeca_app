import json
import unittest
from datetime import datetime, timezone

from horeca_ops.operational_stats import Metric, OperationalStats
from manager_operational_metrics_wsgi import make_app


class ManagerOperationalMetricsWsgiTests(unittest.TestCase):
    def setUp(self):
        stamp = datetime(2026, 12, 3, 14, 0, tzinfo=timezone.utc)
        self.stats = OperationalStats(
            venue_id="venue-a",
            generated_at=stamp,
            actual_clocked_in_staff=Metric(2, "available", "kiosk", stamp),
            scheduled_staff=Metric(3, "available", "roster", stamp),
            upcoming_shifts=Metric(1, "available", "roster", stamp),
            pending_requests=Metric(0, "available", "tasks", stamp),
            accepted_orders=Metric(4, "available", "orders", stamp),
            open_kitchen_tickets=Metric(None, "unavailable", "kds", None),
            occupied_tables=Metric(5, "available", "tables", stamp),
            captured_sales_cents=Metric(12345, "available", "settled_mock", stamp),
        )

    def call(self, principal, *, query="", path="/api/v1/manager/operational-metrics", method="GET"):
        statuses = []

        def resolve(_environ):
            return principal

        def load_metrics(venue_id, range_name):
            self.assertEqual(venue_id, "venue-a")
            self.assertIn(range_name, ("day", "week", "month"))
            return self.stats

        app = make_app(resolve_session=resolve, load_metrics=load_metrics)
        environ = {
            "PATH_INFO": path,
            "REQUEST_METHOD": method,
            "QUERY_STRING": query,
            "HTTP_X_VENUE_ID": "attacker-venue",
        }
        response = app(environ, lambda status, headers: statuses.append((status, dict(headers))))
        return statuses[0], json.loads(b"".join(response))

    def test_manager_get_is_venue_scoped_to_trusted_session(self):
        status, payload = self.call({"authenticated": True, "role": "manager", "venue_id": "venue-a"})
        self.assertEqual(status[0], "200 OK")
        self.assertEqual(payload["venue"]["id"], "venue-a")
        self.assertEqual(payload["kpis"]["actual_clocked_in_staff"]["value"], 2)
        self.assertEqual(status[1]["Cache-Control"], "no-store")

    def test_owner_is_authorized(self):
        self.assertEqual(
            self.call({"authenticated": True, "role": "owner", "venue_id": "venue-a"})[0][0],
            "200 OK",
        )

    def test_unauthenticated_is_rejected(self):
        self.assertEqual(
            self.call({"authenticated": False, "role": "manager", "venue_id": "venue-a"})[0][0],
            "401 Unauthorized",
        )

    def test_non_manager_is_rejected(self):
        self.assertEqual(
            self.call({"authenticated": True, "role": "staff", "venue_id": "venue-a"})[0][0],
            "403 Forbidden",
        )

    def test_missing_trusted_venue_is_rejected(self):
        self.assertEqual(
            self.call({"authenticated": True, "role": "manager"})[0][0],
            "401 Unauthorized",
        )

    def test_client_venue_does_not_override_session_scope(self):
        status, payload = self.call(
            {"authenticated": True, "role": "manager", "venue_id": "venue-a"},
            query="range=week&venue_id=attacker-venue",
        )
        self.assertEqual(status[0], "400 Bad Request")

    def test_invalid_range_is_rejected(self):
        self.assertEqual(
            self.call(
                {"authenticated": True, "role": "manager", "venue_id": "venue-a"},
                query="range=year",
            )[0][0],
            "400 Bad Request",
        )

    def test_write_method_is_rejected(self):
        self.assertEqual(
            self.call(
                {"authenticated": True, "role": "manager", "venue_id": "venue-a"},
                method="POST",
            )[0][0],
            "405 Method Not Allowed",
        )

    def test_missing_data_is_explicitly_preserved(self):
        _, payload = self.call(
            {"authenticated": True, "role": "manager", "venue_id": "venue-a"},
        )
        kpi = payload["kpis"]["open_kitchen_tickets"]
        self.assertIsNone(kpi["value"])
        self.assertEqual(kpi["status"], "unavailable")
        self.assertIsNone(kpi["as_of"])


if __name__ == "__main__":
    unittest.main()
