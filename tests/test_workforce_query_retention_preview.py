from datetime import datetime, timezone
import pytest
from backend.workforce_query_retention_preview import preview_query_ledger_retention

CUTOFF = datetime(2026, 12, 13, 12, tzinfo=timezone.utc)


def test_preview_is_venue_scoped_and_counts_only_unheld_expired_rows():
    rows = [
        {"id": 1, "venue_id": "a", "expires_at": "2026-12-01T00:00:00+00:00"},
        {"id": 2, "venue_id": "a", "expires_at": "2026-12-01T00:00:00+00:00"},
        {"id": 3, "venue_id": "a", "expires_at": "2026-12-20T00:00:00+00:00"},
        {"id": 4, "venue_id": "b", "expires_at": "2026-12-01T00:00:00+00:00"},
    ]
    result = preview_query_ledger_retention(rows, venue_id="a", cutoff=CUTOFF,
                                            legal_hold_ids={2})
    assert result["counts"] == {"eligible": 1, "held": 1, "not_expired": 1, "invalid": 0}
    assert result["destructive"] is False
    assert "id" not in result and "actor_id" not in result


def test_malformed_and_naive_expiry_fail_closed():
    rows = [{"id": 1, "venue_id": "a", "expires_at": "bad"},
            {"id": 2, "venue_id": "a", "expires_at": "2026-12-01T00:00:00"}]
    result = preview_query_ledger_retention(rows, venue_id="a", cutoff=CUTOFF,
                                            legal_hold_ids=set())
    assert result["counts"]["eligible"] == 0
    assert result["counts"]["invalid"] == 2


def test_missing_hold_state_is_rejected():
    with pytest.raises(ValueError):
        preview_query_ledger_retention([], venue_id="a", cutoff=CUTOFF,
                                       legal_hold_ids=None)


def test_untrusted_or_naive_cutoff_is_rejected():
    with pytest.raises(ValueError):
        preview_query_ledger_retention([], venue_id="a",
            cutoff=datetime(2026, 12, 13, 12), legal_hold_ids=set())
    with pytest.raises(ValueError):
        preview_query_ledger_retention([], venue_id=" ", cutoff=CUTOFF,
                                       legal_hold_ids=set())


def test_input_rows_are_not_mutated():
    row = {"id": 1, "venue_id": "a", "expires_at": "2026-12-01T00:00:00+00:00"}
    original = dict(row)
    preview_query_ledger_retention([row], venue_id="a", cutoff=CUTOFF,
                                   legal_hold_ids=set())
    assert row == original


def test_hold_state_argument_is_mandatory():
    with pytest.raises(TypeError):
        preview_query_ledger_retention([], venue_id="a", cutoff=CUTOFF)
