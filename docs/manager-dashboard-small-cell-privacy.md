# Manager dashboard small-cell privacy gate

Date: 2026-12-13
Status: implemented helper and focused tests; not a legal anonymisation guarantee.

The dashboard now has a narrow display-layer rule for staff-count aggregates:
positive counts below a configurable minimum (default 3) are returned as
`status=suppressed`, `value=null`, reason `small_cell_privacy`. Exact zero
remains a genuine available zero; unavailable remains unavailable. Scheduled,
clocked-in and upcoming-shift counts are in scope. Table occupancy and other
operational counts are not silently changed by this staff-specific helper.

The helper requires an authenticated manager/owner principal and matches the
dashboard venue to the principal's server-derived venue. It accepts only
offline trusted snapshot sources and never upgrades a snapshot to live. It
copies the input rather than mutating the caller's object.

This threshold is a conservative product default, not a universal GDPR
anonymisation threshold. Repeated queries, differencing, small venue cohorts,
time-series adjacency and combinations with other dashboard fields can still
permit inference. Before exposure, apply query/window controls and review the
venue-specific re-identification risk; do not claim anonymity solely because
this mask is enabled. No employee-level records, health data, wage data or
disciplinary decisions are introduced.
