# 2026-12-17 — Workforce import-boundary collision inventory

## Scope
One bounded prerequisite for the employee break self-service implementation: identify same-basename Python modules that make a broad import-root fix unsafe. This is a source-layout inventory, not a claim that imports or tests were repaired.

## Verified source snapshot
- Repository: `kevsm92/horeca_app`
- Target: `develop`
- Inspected tree commit: `d1318c8204559c2d9e5fa084cf3330bad4ae2b9b`
- 764 Python files across roots: backend (303), repository root (218), prototypes (161), tests (41), horeca_ops (9), python (7), reference (5), and smaller package roots.
- The previous exact-head CI inventory recorded 177/177 pytest collection errors as `ModuleNotFoundError`; it explicitly warned that multiple source roots and duplicate module names make blanket `sys.path` mutation unsafe.

## Workforce-relevant basename collisions
| Basename | Conflicting paths | Risk |
|---|---|---|
| `roster_overlap.py` | `backend/roster_overlap.py`, `prototypes/roster_overlap.py` | A top-level import can resolve the wrong implementation depending on test path order. |
| `roster_publish.py` | `backend/roster_publish.py`, `roster_publish.py` | Same-name backend and root modules can shadow each other. |
| `roster_week.py` | `backend/roster_week.py`, `prototypes/roster_week.py`, `python/roster_week.py` | Three implementations make global path injection especially ambiguous. |
| `weekly_roster.py` | `backend/weekly_roster.py`, `prototypes/weekly_roster.py` | Import resolution can silently select a prototype. |
| `manager_kpi_snapshot.py` | `backend/manager_kpi_snapshot.py`, `python/manager_kpi_snapshot.py` | Metrics imports need an explicit source namespace. |
| `test_roster_publish.py` | `backend/test_roster_publish.py`, `tests/test_roster_publish.py` | Duplicate test basenames can collide under some pytest import modes. |
| `test_roster_week.py` | `prototypes/test_roster_week.py`, `python/tests/test_roster_week.py` | Prototype and Python integration tests need distinct package identity. |

## Safe remediation decision
1. Do not add a repository-wide `sys.path` mutation or exclude tests to make collection appear green.
2. Establish explicit package identities for backend, prototypes and python roots, after checking relative imports and import cycles.
3. Convert one bounded workforce slice (starting with roster modules) to fully qualified package imports; give test directories package identity or unique test module names.
4. Run collection for that slice under the same Python 3.12 and pytest command used by CI, then add focused behavior tests before broadening.
5. Keep the employee break projection read-only and separate from kiosk event creation. Its pending projection must filter by server-authenticated venue and staff before parsing unrelated rows, expose only allowlisted event fields, and preserve unresolved starts without manufacturing end events.

## Limits and status
- No executable source changed in this increment.
- No local interpreter or test command was run; therefore no passing tests are claimed.
- The latest tree was inspected directly, but this connector snapshot does not provide a successful CI status check for the inspected head. The last detailed CI evidence in the repository remains red and must not be treated as resolved.
- `main` is read-only and remains untouched by this milestone.
- €0 spend; synthetic data only; no deployment, external services, employee records or live attendance actions.

## Next dependency
Choose one roster import pair, inspect its imports and consumers, then perform a package-qualified conversion with a narrow collection/test gate. Only after the package/import gate is reproducible should the employee break-event projection be implemented.
