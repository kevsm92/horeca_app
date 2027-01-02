from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Iterable, Optional
from .station_coverage import ShiftCoverageRecord, StationCoverage, aggregate_station_coverage

@dataclass(frozen=True)
class Metric:
    value: int | None
    status: str
    source: str | None
    as_of: datetime | None

@dataclass(frozen=True)
class OperationalStats:
    venue_id: str
    generated_at: datetime
    actual_clocked_in_staff: Metric
    scheduled_staff: Metric
    upcoming_shifts: Metric
    pending_requests: Metric
    accepted_orders: Metric
    open_kitchen_tickets: Metric
    occupied_tables: Metric
    captured_sales_cents: Metric
    station_coverage: tuple[StationCoverage, ...] | None

def _require_aware(value: datetime, field: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must be timezone-aware")

def _metric(value: int, *, source: str, as_of: datetime | None, generated_at: datetime, stale_after: timedelta | None) -> Metric:
    status = "mock" if source == "synthetic" else "available"
    if as_of is not None and stale_after is not None and generated_at - as_of > stale_after:
        status = "stale"
    return Metric(value, status, source, as_of)

def unavailable(source: str | None = None) -> Metric:
    return Metric(None, "unavailable", source, None)

def aggregate_operational_stats(*, venue_id: str, generated_at: datetime, clocked_in_staff: Optional[Iterable[object]], scheduled_staff: Optional[Iterable[object]], upcoming_shifts: Optional[Iterable[object]], pending_requests: Optional[Iterable[object]], accepted_orders: Optional[Iterable[object]], open_kitchen_tickets: Optional[Iterable[object]], occupied_tables: Optional[Iterable[object]], captured_sales_cents: Optional[int], station_coverage_records: Iterable[ShiftCoverageRecord] | None = None, source: str = "synthetic", source_as_of: datetime | None = None, stale_after: timedelta | None = None) -> OperationalStats:
    if not isinstance(venue_id, str) or not venue_id.strip():
        raise ValueError("venue_id must be a non-empty string")
    _require_aware(generated_at, "generated_at")
    if source_as_of is not None:
        _require_aware(source_as_of, "source_as_of")
        if source_as_of > generated_at:
            raise ValueError("source_as_of must not be later than generated_at")
    if stale_after is not None and (not isinstance(stale_after, timedelta) or stale_after < timedelta(0)):
        raise ValueError("stale_after must be a non-negative timedelta or None")
    if captured_sales_cents is not None and (not isinstance(captured_sales_cents, int) or isinstance(captured_sales_cents, bool) or captured_sales_cents < 0):
        raise ValueError("captured_sales_cents must be a non-negative integer")
    def count(records: Optional[Iterable[object]]) -> Metric:
        if records is None:
            return unavailable(source)
        return _metric(sum(1 for _ in records), source=source, as_of=source_as_of, generated_at=generated_at, stale_after=stale_after)
    sales = unavailable(source) if captured_sales_cents is None else _metric(captured_sales_cents, source=source, as_of=source_as_of, generated_at=generated_at, stale_after=stale_after)
    coverage = None if station_coverage_records is None else aggregate_station_coverage(
        records=station_coverage_records, server_venue_id=venue_id, at=generated_at
    )
    return OperationalStats(venue_id=venue_id, generated_at=generated_at, actual_clocked_in_staff=count(clocked_in_staff), scheduled_staff=count(scheduled_staff), upcoming_shifts=count(upcoming_shifts), pending_requests=count(pending_requests), accepted_orders=count(accepted_orders), open_kitchen_tickets=count(open_kitchen_tickets), occupied_tables=count(occupied_tables), captured_sales_cents=sales, station_coverage=coverage)
