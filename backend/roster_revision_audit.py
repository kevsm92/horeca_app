"""Append-only audit for synthetic roster revisions, separate from publication."""
import json
from datetime import date, datetime, timezone

def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS roster_revision_audit (
      venue_id TEXT NOT NULL, week_start TEXT NOT NULL,
      revision INTEGER NOT NULL CHECK(revision > 0),
      actor_id TEXT NOT NULL, changed_at_utc TEXT NOT NULL,
      changes_json TEXT NOT NULL, PRIMARY KEY (venue_id, week_start, revision))""")
    for action in ("UPDATE", "DELETE"):
        db.execute(f"""CREATE TRIGGER IF NOT EXISTS roster_revision_no_{action.lower()}
          BEFORE {action} ON roster_revision_audit
          BEGIN SELECT RAISE(ABORT, 'audit immutable'); END""")

def record_revision(db, *, principal, week_start, revision, changed_at, added=(), changed=(), removed=()):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager required")
    venue, actor = getattr(principal, "venue_id", None), getattr(principal, "staff_id", None)
    if any(not isinstance(x, str) or not x.strip() for x in (venue, actor)):
        raise PermissionError("trusted venue and actor required")
    try:
        week = date.fromisoformat(week_start)
    except (ValueError, TypeError):
        raise ValueError("invalid week") from None
    if week.weekday() or week.isoformat() != week_start or type(revision) is not int or revision <= 0:
        raise ValueError("invalid week or revision")
    if not isinstance(changed_at, datetime) or changed_at.tzinfo is None or changed_at.utcoffset() is None:
        raise ValueError("aware timestamp required")
    groups = (added, changed, removed)
    if any(not isinstance(g, (tuple, list)) for g in groups):
        raise ValueError("invalid change IDs")
    ids = [s for group in groups for s in group]
    if not ids or any(not isinstance(s, str) or not s.strip() for s in ids) or len(set(ids)) != len(ids):
        raise ValueError("empty, duplicate or invalid change IDs")
    payload = json.dumps(dict(added=sorted(added), changed=sorted(changed), removed=sorted(removed)), sort_keys=True)
    with db:
        db.execute("INSERT INTO roster_revision_audit VALUES (?, ?, ?, ?, ?, ?)",
                   (venue, week_start, revision, actor, changed_at.astimezone(timezone.utc).isoformat(), payload))
    return revision

def list_revisions(db, *, principal, week_start):
    if not getattr(principal, "authenticated", False) or getattr(principal, "role", None) not in ("manager", "owner"):
        raise PermissionError("manager required")
    venue = getattr(principal, "venue_id", None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError("trusted venue required")
    return [dict(revision=r[0], actor_id=r[1], changed_at_utc=r[2], **json.loads(r[3]))
            for r in db.execute("SELECT revision, actor_id, changed_at_utc, changes_json FROM roster_revision_audit WHERE venue_id=? AND week_start=? ORDER BY revision", (venue, week_start))]
