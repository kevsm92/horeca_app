# 2026-12-17 — pytest collection recovery: package-identity slice

## Scope
One bounded workforce-foundation prerequisite: define and isolate the first safe collection repair for the duplicate test-module import class observed on the current `develop` CI head. This does not change application behavior or suppress tests.

## Verified baseline
The latest recorded exact-head CI triage on 17 December reports CPython 3.12.16, pytest 9.2.0, command `python -m pytest --import-mode=prepend -vv --tb=long`, 1,770 items discovered, 20 collection errors (exit 2). The failure inventory identifies duplicate basenames across `prototypes/menu`, `prototypes/recipes`, root and `tests/`. Examples include `test_recipe_allergen_review.py` and `test_menu_catalog.py` resolving to a different source tree than the collector intended.

The workforce employee break self-service projection remains read-only/domain-only. Its next feature increment depends on restoring deterministic collection; no HTTP exposure or identity trust boundary is relaxed.

## Chosen first repair boundary
Start with the two prototype subpackages implicated by the exact-head inventory:
- `prototypes/menu/`
- `prototypes/recipes/`

Before adding package markers, inspect each directory's current imports and all same-basename tests. Add explicit `__init__.py` markers only where the repository does not already establish package identity. Update only imports proven to resolve incorrectly; prefer package-qualified imports. Do not add a repository-wide `sys.path` mutation, global pytest import-mode change, test exclusion, or broad module rename.

## Focused acceptance gate
1. Confirm both directories and their current package markers from the same commit being repaired.
2. Collect each colliding test by its explicit path and verify pytest imports the intended file.
3. Run both affected test modules; preserve all assertions.
4. Run the exact repository CI command and require zero collection errors before declaring recovery.
5. Record exact head SHA and Actions run URL; a green run on an earlier SHA is not evidence for the repaired head.

## Why source was not changed in this increment
The connector-visible exact-head evidence establishes the failure classes, but this run did not retrieve the complete directory/import graph or execute the repository's Python environment. Writing package markers or changing imports without that inspection risks shadowing existing namespaces and creating further collisions. A documentation-only, narrowly actionable repair boundary is safer than speculative code.

## Guardrails and next dependency
No live staff data, attendance writes, mobile punches, payroll, communications, external services, deployment or spending. Do not expose employee self-service until session-bound identity, venue membership resolution, RBAC, CSRF and the focused projection tests are independently verified. Next: inspect the two package trees at the current `develop` head, apply the minimal package-identity repair, and collect the two affected tests before broadening the fix. `main` remains untouched.
