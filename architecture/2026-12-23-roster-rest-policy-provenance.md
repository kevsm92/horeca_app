# Venue rest-policy provenance for roster advisories — 2026-12-23

## Increment

Adds an immutable, venue-scoped policy value object for the existing rest-gap advisory domain. It requires a policy identifier, configured threshold, effective date range, named approver, legal/policy reference and review date. The policy produces an advisory configuration only for its venue and active dates; expired, future or other-venue policies produce no configuration.

## Legal boundary

The Belgian FPS Employment states the general principle of at least 11 consecutive hours between daily work periods under Article 38ter of the Labour Act of 16 March 1971, but also describes exceptions, including work characterized by split periods (such as restaurant work), and sectoral collective-agreement derogations. Therefore 11 hours must not be encoded as a universal HORECA rule. The current venue's applicable joint-committee agreement, work regulations, worker category and lawful derogations require qualified review before a policy is approved.

References checked 2026-12-23:
- FPS Employment, Rest periods (Dutch): https://werk.belgie.be/nl/themas/arbeidsreglementering/arbeidsduur-en-rusttijden/rusttijden
- FPS Employment, Rest intervals (French): https://emploi.belgique.be/fr/themes/reglementation-du-travail/duree-du-travail-et-temps-de-repos/intervalles-de-repos
- Sectoral social guide HORECA 2023 (official SIOD PDF): https://www.sirs.belgique.be/sites/default/files/Downloads/04_Guide%20Social%20Sectoriel%20Horeca%202023.pdf

## Safeguards and limitations

- No legal threshold, exception, worker category or collective agreement is inferred.
- Approval/provenance fields are mandatory but are not cryptographic signatures or proof of legal validity.
- Output is explicitly advisory-only and states that legal compliance is not determined.
- This module is not wired to an HTTP endpoint, roster publication gate, payroll or employee monitoring.
- Synthetic policy records only; no actual employee data.

## Verification

Focused local command: `python -m unittest -v test_roster_rest_policy` — 8 tests passed.
