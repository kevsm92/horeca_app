import sqlite3
from datetime import date
from pathlib import Path

import pytest

from workforce_policy_profile_store import PolicyProfileConflict, WorkforcePolicyProfileStore
from workforce_policy_resolution import resolve_workforce_policy


@pytest.fixture
def store(tmp_path):
    db = tmp_path / "policy.sqlite"
    with sqlite3.connect(db) as conn:
        conn.executescript((Path(__file__).parent / "migrations" / "2027-01-02_workforce_policy_profiles.sql").read_text())
    return WorkforcePolicyProfileStore(db)


def create(store, **overrides):
    values = dict(policy_id="horeca-worktime", version=1, business_id="biz-a",
        venue_id="venue-a", worker_categories=["employee", "student"],
        effective_from="2027-01-01", effective_until="2027-12-31",
        source_ids=["JC-302-CBA-2027", "WORK-REG-REV-4"])
    values.update(overrides)
    return store.create_draft(**values)


def test_create_and_read_profile_in_resolver_compatible_shape(store):
    profile = create(store)
    assert profile["status"] == "draft"
    assert profile["worker_categories"] == ["employee", "student"]
    assert profile["source_ids"] == ["JC-302-CBA-2027", "WORK-REG-REV-4"]


def test_approval_persists_reviewer_and_immutable_event(store):
    create(store)
    profile = store.approve(business_id="biz-a", venue_id="venue-a", policy_id="horeca-worktime",
        version=1, reviewer_id="reviewer-fictional", approved_at_utc="2027-01-02T03:00:00+01:00", event_id="approval-1")
    assert profile["status"] == "approved"
    assert profile["approved_at_utc"] == "2027-01-02T02:00:00+00:00"
    with store.connect() as db:
        event = db.execute("SELECT reviewer_id,approved_at_utc FROM workforce_policy_approval_event").fetchone()
        assert tuple(event) == ("reviewer-fictional", "2027-01-02T02:00:00+00:00")
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            db.execute("UPDATE workforce_policy_profile SET effective_from='2027-02-01' WHERE policy_id='horeca-worktime'")
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute("DELETE FROM workforce_policy_approval_event")


def test_duplicate_version_and_cross_scope_reads(store):
    create(store)
    with pytest.raises(PolicyProfileConflict):
        create(store)
    assert store.get(business_id="biz-a", venue_id="venue-b", policy_id="horeca-worktime", version=1) is None


def test_unapproved_or_duplicate_approval_rejected(store):
    create(store)
    args = dict(business_id="biz-a", venue_id="venue-a", policy_id="horeca-worktime", version=1,
        reviewer_id="reviewer-fictional", approved_at_utc="2027-01-02T02:00:00Z", event_id="approval-1")
    store.approve(**args)
    with pytest.raises(PolicyProfileConflict):
        store.approve(**dict(args, event_id="approval-2"))


def test_invalid_dates_categories_sources_and_naive_approval_rejected(store):
    with pytest.raises(ValueError):
        create(store, effective_from="2027-99-99")
    with pytest.raises(ValueError):
        create(store, worker_categories=[])
    with pytest.raises(ValueError):
        create(store, source_ids=[])
    create(store)
    with pytest.raises(ValueError):
        store.approve(business_id="biz-a", venue_id="venue-a", policy_id="horeca-worktime",
            version=1, reviewer_id="reviewer", approved_at_utc="2027-01-02T02:00:00", event_id="evt")


def test_database_rejects_mismatched_approval_provenance(store):
    create(store)
    with pytest.raises(sqlite3.IntegrityError, match="provenance mismatch"):
        with store.connect() as db:
            db.execute("UPDATE workforce_policy_profile SET status='approved',reviewer_id='reviewer',approved_at_utc='2027-01-02T00:00:00Z' WHERE policy_id='horeca-worktime'")
            db.execute("INSERT INTO workforce_policy_approval_event VALUES ('bad','biz-a','venue-a','horeca-worktime',1,'other','2027-01-02T00:00:00Z')")


def test_persisted_approved_profile_resolves_with_existing_domain_resolver(store):
    create(store)
    store.approve(business_id="biz-a", venue_id="venue-a", policy_id="horeca-worktime",
        version=1, reviewer_id="reviewer-fictional", approved_at_utc="2027-01-02T02:00:00Z", event_id="approval-1")
    profile = store.get(business_id="biz-a", venue_id="venue-a", policy_id="horeca-worktime", version=1)
    result = resolve_workforce_policy([profile], business_id="biz-a", venue_id="venue-a",
        worker_category="employee", shift_date=date(2027, 1, 2))
    assert result["status"] == "resolved"
    assert result["policy_id"] == "horeca-worktime"
    assert result["source_ids"] == ("JC-302-CBA-2027", "WORK-REG-REV-4")


def test_approved_profile_rejects_late_category_or_source_additions(store):
    create(store)
    store.approve(business_id="biz-a", venue_id="venue-a", policy_id="horeca-worktime",
        version=1, reviewer_id="reviewer-fictional", approved_at_utc="2027-01-02T02:00:00Z", event_id="approval-1")
    with store.connect() as db:
        with pytest.raises(sqlite3.IntegrityError, match="only be added to drafts"):
            db.execute("INSERT INTO workforce_policy_category VALUES ('horeca-worktime',1,'contractor')")
        with pytest.raises(sqlite3.IntegrityError, match="only be added to drafts"):
            db.execute("INSERT INTO workforce_policy_source VALUES ('horeca-worktime',1,'new-source')")


def test_list_versions_returns_newest_first_and_includes_review_state(store):
    create(store, version=1)
    create(store, version=2, effective_from="2027-02-01")
    store.approve(business_id="biz-a", venue_id="venue-a", policy_id="horeca-worktime",
        version=1, reviewer_id="reviewer-fictional", approved_at_utc="2027-01-02T02:00:00Z", event_id="approval-1")
    profiles = store.list_versions(business_id="biz-a", venue_id="venue-a", policy_id="horeca-worktime")
    assert [profile["version"] for profile in profiles] == [2, 1]
    assert [profile["status"] for profile in profiles] == ["draft", "approved"]
    assert profiles[0]["worker_categories"] == ["employee", "student"]
    assert profiles[1]["source_ids"] == ["JC-302-CBA-2027", "WORK-REG-REV-4"]


def test_list_versions_is_scoped_to_exact_business_and_venue(store):
    create(store)
    assert store.list_versions(business_id="biz-a", venue_id="venue-b", policy_id="horeca-worktime") == []
    assert store.list_versions(business_id="biz-b", venue_id="venue-a", policy_id="horeca-worktime") == []


def test_list_versions_rejects_missing_scope(store):
    with pytest.raises(ValueError):
        store.list_versions(business_id="biz-a", venue_id=" ", policy_id="horeca-worktime")
