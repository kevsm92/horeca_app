"""Provenance-bearing venue policy for roster rest-gap advisories.

No Belgian legal threshold or derogation is inferred here. A competent manager
must record the applicable, independently validated rule before this policy is
used. This object configures an advisory; it is not a compliance determination.
"""
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class RestPolicy:
    policy_id: str
    venue_id: str
    minimum_rest_minutes: int
    effective_from: date
    effective_until: date | None
    approved_by: str
    legal_basis_reference: str
    reviewed_on: date

    def __post_init__(self):
        for field in ("policy_id", "venue_id", "approved_by", "legal_basis_reference"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty provenance value")
        if type(self.minimum_rest_minutes) is not int or not 1 <= self.minimum_rest_minutes <= 10080:
            raise ValueError("minimum_rest_minutes must be an integer from 1 to 10080")
        if type(self.effective_from) is not date:
            raise ValueError("effective_from must be a date")
        if self.effective_until is not None and type(self.effective_until) is not date:
            raise ValueError("effective_until must be a date or None")
        if self.effective_until is not None and self.effective_until < self.effective_from:
            raise ValueError("effective_until cannot precede effective_from")
        if type(self.reviewed_on) is not date:
            raise ValueError("reviewed_on must be a date")
        if self.reviewed_on > self.effective_from:
            raise ValueError("policy must be reviewed no later than its effective date")

    def applies_to(self, *, venue_id: str, service_date: date) -> bool:
        if venue_id != self.venue_id:
            return False
        if type(service_date) is not date:
            raise ValueError("service_date must be a date")
        return self.effective_from <= service_date and (
            self.effective_until is None or service_date <= self.effective_until
        )

    def advisory_config(self, *, venue_id: str, service_date: date) -> dict | None:
        """Return a safe advisory configuration only within this policy scope."""
        if not self.applies_to(venue_id=venue_id, service_date=service_date):
            return None
        return {
            "venue_id": self.venue_id,
            "minimum_rest_minutes": self.minimum_rest_minutes,
            "policy_id": self.policy_id,
            "approved_by": self.approved_by,
            "legal_basis_reference": self.legal_basis_reference,
            "reviewed_on": self.reviewed_on.isoformat(),
            "effective_from": self.effective_from.isoformat(),
            "effective_until": self.effective_until.isoformat() if self.effective_until else None,
            "advisory_only": True,
            "legal_compliance_determined": False,
        }
