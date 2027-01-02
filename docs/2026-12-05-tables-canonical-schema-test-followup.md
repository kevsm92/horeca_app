# Tables hardening follow-up — canonical-schema test boundary

Date: 2026-12-05
Target: `develop`
Scope: one focused hardening finding from the current tables regression review.
Data and execution: synthetic/offline only.

## Finding

The checked-in SQLite race and capacity tests exercise explicit schema strings embedded in their test modules. The current hardening note describes the production-domain DDL and guards, but the reviewed test modules do not import a single shared schema/migration artifact. This creates a schema-drift risk: a regression can pass against a test-local schema while the application schema changes independently.

This is not evidence that the guards are absent. It is a test-fixture provenance gap.

## Required follow-up

1. Identify the canonical table foundation DDL/migration used by the domain implementation.
2. Extract test setup into a shared fixture that applies that exact DDL, rather than maintaining parallel SQL strings.
3. Keep each race test on independent on-disk SQLite connections and preserve bounded joins/timeouts.
4. Retain the assertions for one active session per venue/table, one active session per venue/booking, physical capacity, occupied-table deactivation, and close/deactivation serial outcomes.
5. Add a fixture provenance assertion (schema version or migration checksum) so tests fail when the canonical migration is not the one loaded.
6. Run the focused race suite repeatedly and the full tables domain suite before declaring the fixture migration complete.

## Acceptance criteria

- Every SQLite table concurrency/capacity test applies the same canonical schema version as the domain.
- Two competing connections still yield exactly one winner for a shared table and for a shared booking.
- Cross-venue rows remain isolated.
- Shrinking capacity below active guest count and deactivating an occupied table remain rejected without partial mutation.
- No HTTP exposure or authorization claim is implied; the table domain remains offline until authenticated, server-derived venue scope, RBAC, CSRF/origin controls, and route-level negative tests are verified.

## Verification limitation in this run

The latest `develop` README and hardening note were readable, and the note identifies the race-test files. The GitHub file reader returned 404 for the canonical source and several older test paths, so the exact canonical DDL could not be inspected or executed in this run. No code or test result is claimed. This follow-up records the narrow dependency instead of fabricating a passing regression run.

## Next dependency

Restore reliable read access to the exact `develop` tree (including the canonical table foundation and migrations), then implement the shared fixture and run the acceptance suite before any stable-branch integration.
