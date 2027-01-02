# Deployment artifact inventory — 2026-12-14

## Purpose

Record a bounded, reproducible inventory of the deployment-related files that were directly checked on `develop`. This is not a full repository-tree audit.

## Direct observations

| Path | Result | What it establishes |
|---|---|---|
| `frontend/package.json` | Present | React/Vite client package. Scripts: `dev` binds to `127.0.0.1`; `build` runs `vite build`; `test` runs `node --test tests/*.test.js`. Runtime dependencies listed are React and React DOM; Vite is a development dependency. |
| `pyproject.toml` at repository root | Not found (404) | No root-level Python project manifest at this path. Does not rule out nested Python packages or other dependency declarations. |
| `requirements.txt` at repository root | Not found (404) | No root-level pip requirements file at this path. Does not rule out nested requirements files or another Python packaging format. |
| `.github/workflows/tests.yml` | Not found (404) | No workflow at this exact path. Other workflow filenames or locations were not enumerated. |

## Consequences

- A client build command is documented in the package manifest, but it was **not run** in this review.
- A Node test command is documented, but it was **not run** in this review.
- The package manifest is not evidence that the full product is a static-only application. It describes only the frontend package.
- Python backend packaging, runtime entry points, dependency locking, migration execution and backend test commands remain unverified.
- A missing workflow at one guessed path is not evidence that the repository has no CI.

## Deployment decision

This inventory does not satisfy release evidence. Keep deployment blocked and the application offline/local. Do not infer a safe static demo from the existence of a Vite build script. Inspect the complete source tree and exact build output before any future static-demo decision.

## Next bounded verification

Enumerate the complete `develop` tree, identify all backend manifests and CI workflow files, then run only the repository-documented build/tests in a clean environment when the complete source is available. Preserve synthetic data and €0 constraints. Do not create hosting accounts, credentials or trials.
