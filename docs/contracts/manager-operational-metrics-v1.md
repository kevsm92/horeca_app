# Manager operational metrics — frontend contract v1

Status: **proposed frontend contract, not an implemented Python route**.

The React manager dashboard reserves a time-series view for authoritative operational observations. The separate HORECA Python development schedule owns the server implementation and integration.

## Request

**HTTP:** `GET /api/v1/manager/operational-metrics`

The authenticated browser session supplies normal session/CSRF context as required by the Python application. The browser does not supply or override venue/tenant scope.

Suggested query parameters:

- `range=day|week|month`
- optional `from` / `to` ISO-8601 dates when the Python API supports explicit ranges

## Response envelope

```json
{
  "version": "1",
  "venue": {
    "id": "server-derived-id",
    "name": "Bistro Noord"
  },
  "range": "week",
  "timezone": "Europe/Brussels",
  "series": [
    {
      "timestamp": "2026-12-03T10:00:00+01:00",
      "orders": 18,
      "occupied_tables": 5
    }
  ],
  "kpis": {
    "captured_revenue_cents": 0,
    "actual_staff_attendance": 0
  },
  "freshness": {
    "observed_at": "2026-12-03T14:00:00+01:00"
  }
}
```

The example values above are **schema examples only**, not synthetic venue data and not a prediction of the eventual API response.

## Server requirements

The Python API must:

1. authenticate and authorize the active session;
2. derive venue/tenant scope server-side;
3. return only records authorized for that venue;
4. distinguish captured revenue from order value;
5. distinguish actual attendance from scheduled shifts;
6. define the timezone and timestamp semantics;
7. return an explicit response version;
8. define concurrency/freshness semantics for operational reads.

## Frontend state mapping

The existing dashboard supports these presentation states:

- `unavailable` — route not connected;
- `loading` — request in progress;
- `empty` — authorized source returned no records;
- `error` — request failed;
- `stale` — freshness cannot be confirmed;
- `forbidden` — current session is not authorized.

Until the Python endpoint is implemented and verified, the chart remains empty. React must not manufacture a line from fictional orders, table occupancy, scheduled shifts, or demo KPI values.

## Runtime architecture

React consumes this contract over HTTP/JSON in the browser. Node/npm/Vite remain build/test tooling only. No Node runtime API, proxy/BFF, WebSocket service, or second persistence layer is part of this contract.