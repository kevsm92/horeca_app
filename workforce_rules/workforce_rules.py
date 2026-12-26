"""Deterministic, advisory-only effective-dated workforce rule selection."""
from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Optional, Sequence


class ReviewStatus(str, Enum):
    UNREVIEWED = "unreviewed"
    LEGAL_REVIEW_REQUIRED = "legal_review_required"
    APPROVED_FOR_ADVISORY = "approved_for_advisory"
    WITHDRAWN = "withdrawn"


class EvaluationStatus(str, Enum):
    ADVISORY_PASS = "advisory_pass"
    BLOCKED_UNKNOWN_SCOPE = "blocked_unknown_scope"
    HUMAN_REVIEW_REQUIRED = "human_review_required"


@dataclass(frozen=True)
class VenueClassification:
    venue_id: str
    jurisdiction: str
    sector_code: Optional[str]
    verified: bool


@dataclass(frozen=True)
class WorkerScope:
    category: str


@dataclass(frozen=True)
class RuleVersion:
    rule_id: str
    jurisdiction: str
    sector_code: str
    worker_category: str
    rule_kind: str
    effective_from: date
    effective_until: Optional[date]  # exclusive
    review_status: ReviewStatus
    source_url: str
    source_version: str

    def __post_init__(self):
        required = (self.rule_id, self.jurisdiction, self.sector_code,
                    self.worker_category, self.rule_kind, self.source_url,
                    self.source_version)
        if any(not value.strip() for value in required):
            raise ValueError("rule identifiers, scope and provenance are required")
        if self.effective_until is not None and self.effective_until <= self.effective_from:
            raise ValueError("effective_until must be later than effective_from")

    def applies_on(self, day: date) -> bool:
        return self.effective_from <= day and (
            self.effective_until is None or day < self.effective_until
        )


@dataclass(frozen=True)
class Evaluation:
    status: EvaluationStatus
    venue_id: str
    effective_date: date
    rule_ids: tuple[str, ...]
    reason: str


def validate_catalogue(rules: Sequence[RuleVersion]) -> None:
    """Reject intersecting intervals for an identical jurisdiction/scope/kind."""
    ordered = sorted(rules, key=lambda r: (
        r.jurisdiction, r.sector_code, r.worker_category, r.rule_kind,
        r.effective_from, r.rule_id
    ))
    active = None
    active_end = None
    active_key = None
    for rule in ordered:
        key = (rule.jurisdiction, rule.sector_code,
               rule.worker_category, rule.rule_kind)
        if key != active_key:
            active, active_end, active_key = rule, rule.effective_until, key
            continue
        if active_end is None or rule.effective_from < active_end:
            raise ValueError(f"overlapping rule intervals: {active.rule_id}, {rule.rule_id}")
        if rule.effective_until is None or rule.effective_until > active_end:
            active, active_end = rule, rule.effective_until


def resolve_rules(*, venue: VenueClassification, worker: WorkerScope,
                  day: date, rules: Sequence[RuleVersion]) -> Evaluation:
    """Select approved advisory rules; unknown classification fails closed."""
    if not venue.verified or not venue.sector_code:
        return Evaluation(EvaluationStatus.BLOCKED_UNKNOWN_SCOPE, venue.venue_id,
                          day, (), "venue sector classification is not verified")
    if not worker.category.strip():
        return Evaluation(EvaluationStatus.HUMAN_REVIEW_REQUIRED, venue.venue_id,
                          day, (), "worker category is missing")
    validate_catalogue(rules)
    matches = [r for r in rules if
               r.jurisdiction == venue.jurisdiction and
               r.sector_code == venue.sector_code and
               r.worker_category == worker.category and r.applies_on(day)]
    pending = [r for r in matches if r.review_status in (
        ReviewStatus.UNREVIEWED, ReviewStatus.LEGAL_REVIEW_REQUIRED)]
    if pending or any(r.review_status == ReviewStatus.WITHDRAWN for r in matches):
        return Evaluation(EvaluationStatus.HUMAN_REVIEW_REQUIRED, venue.venue_id,
                          day, tuple(sorted(r.rule_id for r in matches)),
                          "matching rule requires review or is withdrawn")
    approved = [r for r in matches if r.review_status == ReviewStatus.APPROVED_FOR_ADVISORY]
    return Evaluation(EvaluationStatus.ADVISORY_PASS, venue.venue_id, day,
                      tuple(sorted(r.rule_id for r in approved)),
                      "selection only; no legal compliance or payroll decision")
