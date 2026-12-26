# 2026-12-17 — pytest package identity: exact-path inspection

## Scope and inspected revision
This is a bounded follow-up to the collection-recovery triage, based on `develop` at
`afabcbacc9ba26e9670c94bf606cc6c430d116e1`. No application behavior is changed.

Inspected the current CI workflow and the two prototype test modules identified by
the prior collision inventory:
- `prototypes/menu/test_menu_catalog.py`
- `prototypes/recipes/test_recipe_allergen_review.py`

The workflow runs CPython 3.12 with
`python -m pytest --import-mode=prepend -vv --tb=long`. It explicitly explains
why importlib mode was abandoned: sibling modules imported from backend and
prototype directories were no longer on the import path.

## Verified repository facts
- Both prototype test modules use unqualified sibling imports:
  - menu test: `from menu_catalog import ...`
  - recipe test: `from recipe_allergen_review import ...`
- Neither `prototypes/menu/__init__.py` nor
  `prototypes/recipes/__init__.py` exists at the inspected head (GitHub
  contents lookup returned 404 for each exact path).
- The test files are distinct in content and exercise separate domains. Their
  imports must continue resolving to their adjacent prototype implementations.
- This inspection did not establish the complete duplicate-basename graph or
  prove the behavior of pytest's importer after a package-marker change.

## Decision
Do not add package markers or rewrite imports speculatively in this increment.
Package markers can change pytest's module identity and import root; with the
workflow's prepend mode and existing unqualified sibling imports, a partial
repair could simply trade one collision for a different import failure.

The next code increment should:
1. inspect `prototypes/menu/menu_catalog.py` and
   `prototypes/recipes/recipe_allergen_review.py`, plus all same-basename test
   paths and package markers at the same head;
2. choose one collision family and a single consistent import strategy;
3. add only the minimum package markers/import qualification required;
4. run the two affected test files and inspect their imported module paths;
5. run the exact CI collection command and require zero collection errors
   before describing the suite as recovered.

## Verification and safeguards
This run performed read-only GitHub source inspection. It did not execute Python,
pytest, or GitHub Actions, so there are no new test-pass claims. No test was
excluded, no assertions weakened, and no global import-path mutation proposed.

No staff/guest production data, live attendance writes, mobile punches, payroll,
external communications, paid services, deployment, or credentials were used.
`main` was not modified.
