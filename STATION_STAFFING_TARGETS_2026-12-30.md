# Station staffing target assessment — 2026-12-30

This increment adds a planning-only comparison between explicitly supplied venue/station staffing targets and the existing station coverage projection.

- Targets are configuration inputs; the module does not invent statutory or sector minimum staffing rules.
- Scheduled headcount and actual open kiosk-punch headcount remain separate. A scheduled shift never implies presence.
- A missing coverage source returns `None`; an explicitly empty source is treated as zero observations.
- A station configured with a target but no observed shift is returned with zero scheduled/present counts and a visible gap.
- Gaps are clamped at zero; surplus is not presented as a negative gap.
- This is a manager planning signal only, not a worker performance score, compliance verdict, or disciplinary trigger.
- No personal staff details are returned; only station-level aggregates are used.

Focused tests cover target-only stations, separate scheduled/present gaps, unavailable vs empty data, invalid counts, duplicate station rows and impossible present-over-scheduled input.

Targets must be approved and maintained by the venue. Future API work must derive venue scope from the authenticated manager context and avoid accepting a client-supplied venue identifier.
