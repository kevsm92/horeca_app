# Employee membership self-service history — 2027-01-01

## Increment
Added a domain-only, bounded read projection so an authenticated worker can inspect the lifecycle state changes for their own venue membership (for example pending → active or suspension/end). This complements, and does not duplicate, the manager-scoped history read.

## Trust and privacy boundaries
- Authentication, business, venue and staff-identity scope must originate from a verified server principal; the function accepts no client-selected tenant identifiers.
- The membership lookup is constrained by business + venue + membership ID, then the stored staff identity must match the principal.
- Unknown and foreign membership IDs return the same empty page.
- Existing revision-keyset pagination is reused; page limits and cursor validation remain in the shared primitive.
- The employee projection exposes only membership ID, revision, state transition and event time. Reviewer actor IDs and manager reason categories are excluded.
- This is not an HTTP endpoint and must not be exposed until the application's authenticated session and route authorization integration is independently verified.

## Focused tests
The new pytest module covers own-record projection, internal metadata redaction, pagination propagation, foreign/unknown indistinguishability, and fail-closed authentication/trusted scope.

## Compliance notes
Employee access to their own personnel information is consistent with the Belgian Data Protection Authority's employee-file guidance. Actual deployment still requires purpose limitation, transparent employee information, role-limited third-party access and per-document retention decisions. This feature does not introduce monitoring, payroll, absence diagnoses, automated decisions or disciplinary functionality.

## Verification status
Source and test are committed as one increment. GitHub Actions on the new commit is the execution authority for the pytest result; no local test result is claimed by this document.
