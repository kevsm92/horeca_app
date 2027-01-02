# 2026-12-17 — pytest package-identity repair: first bounded slice

## Scope
Define the first reversible collection repair for the workforce implementation gate. This is a package-layout change plan, not a claim that source or tests were changed. It deliberately isolates the duplicate-module-name failure before touching employee attendance behavior.

## Exact baseline inspected
- Repository: `kevsm92/horeca_app`
- Current `develop`: `9cc1fd4731ced22ec784f85829318550e0e6943b`
- Current `main`: `46115441ddb73212178a6d24f5e5cf832485b3e7` (unchanged)
- Latest workflow at this head: Python tests run #428, [run 50132039493](https://github.com/kevsm92/horeca_app/actions/runs/50132039493), completed **failure**.
- Previous exact-head diagnosis records 1,770 collected / 20 collection errors, including same-basename tests under `prototypes/menu`, `prototypes/recipes`, root, `backend`, and `tests`.

## First repair slice — nested prototype test packages only
1. Inspect whether `prototypes/menu` and `prototypes/recipes` already contain package markers and whether either tree relies on being imported as a top-level test module.
2. Add `__init__.py` markers to those two directories only if absent. Do not add a repository-wide `sys.path` shim and do not alter `pytest.ini` or switch import mode in this slice.
3. Add a collection-only regression check that imports/collects the two same-basename test modules under their fully qualified package names. It must prove both modules are distinct module objects with distinct `__file__` values.
4. Run, in order:
   - `python -m pytest --collect-only -q prototypes/menu/test_recipe_allergen_review.py prototypes/recipes/test_recipe_allergen_review.py`
   - `python -m pytest --import-mode=prepend -q prototypes/menu/test_recipe_allergen_review.py prototypes/recipes/test_recipe_allergen_review.py`
5. If collection succeeds but execution fails, report that as a separate behavioral failure; do not broaden this repair automatically.

## Explicit non-goals
- Do not blanket-ignore, deselect or rename tests to hide collisions.
- Do not change workforce domain logic, break event records, roster authorization or employee projections.
- Do not resolve the separate `purchasing.py` / `purchasing/` namespace collision in this commit.
- Do not change the root/backend/test-directory collisions in this commit.
- Do not relax tenant isolation, kiosk-only punch authority, privacy allowlists or release gates.

## Acceptance / stop conditions
The slice is complete only if both test files are independently collectable and the focused execution command passes. If either directory has package-relative import assumptions that make the marker unsafe, stop and document the specific import failure rather than forcing the change. The full CI command remains a required later gate; a focused pass is not a release pass.

## Current outcome
This run inspected the exact current branch head, main head and latest CI run. It did not modify runtime or test code and did not run local tests. The next code increment is the two-directory package-identity repair above; workforce break self-service projection remains blocked until deterministic collection is restored.
