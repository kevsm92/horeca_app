# Manager KPI availability contract — draft v1 (2026-12-01)

Scope: issue #4, Python manager dashboard API; **design only**, not a deployed endpoint. No verified backend source was reachable in this run. This document must not be interpreted as implemented functionality.

Proposed authenticated `GET /api/v1/manager/operational-snapshot`: manager-only; server resolves venue from authenticated session (never accepts a caller-selected venue); JSON `schema_version: "1"`, `data_mode: "synthetic"`, `venue_timezone: "Europe/Brussels"`, `generated_at` (offset-aware ISO-8601), and `metrics` keyed by `clocked_in_staff`, `scheduled_staff`, `accepted_orders`, `open_kitchen_tickets`, `occupied_tables`, `captured_sales_cents`.

Each metric has `status` (`available`, `stale`, `unavailable`), `value` (nonnegative integer or null), `observed_at` (offset-aware timestamp or null), and `source` (source identifier or null). For `unavailable`, value/observed_at/source MUST all be null; for available/stale, all MUST be present. `captured_sales_cents` adds `currency: "EUR"`; never confuse order value with captured payments. A genuine zero is permitted only with verified data. Scheduled shifts MUST NOT be counted as actual attendance; clocked-in staff requires trusted kiosk punch evidence. Stale data must be visibly labeled, not silently shown as live.

On unauthorized requests, return 401/403 without KPI or venue leakage; do not reveal existence of other venues. No fake live numbers, no external calls, no payroll/health attributes, no mobile punches. Synthetic fixture validation was performed locally against a companion draft JSON Schema (1 accepted fixture, 3 rejected invalid fixtures); that schema is not yet integrated with repository tests.

Follow-up: inspect actual Python API/domain modules and implement manager-scoped query, source timestamps, role/tenant negative tests, then connect React through existing API client. No deployment until all security gates are verified.