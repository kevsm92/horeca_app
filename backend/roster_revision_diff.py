"""Manager-only offline roster revision comparison; never publishes or infers presence."""
from datetime import datetime, timezone


def compare_roster_revisions(*, principal, before, after):
    if not getattr(principal, 'authenticated', False) or getattr(principal, 'role', None) not in ('manager', 'owner'):
        raise PermissionError('manager authentication required')
    venue = getattr(principal, 'venue_id', None)
    if not isinstance(venue, str) or not venue.strip():
        raise PermissionError('trusted venue required')

    def index(snapshot):
        if not isinstance(snapshot, dict) or snapshot.get('venue_id') != venue:
            raise ValueError('venue mismatch')
        revision = snapshot.get('revision')
        if type(revision) is not int or revision < 0:
            raise ValueError('invalid revision')
        rows = snapshot.get('shifts')
        if not isinstance(rows, list):
            raise ValueError('invalid shifts')
        indexed = {}
        for row in rows:
            if not isinstance(row, dict) or row.get('venue_id') != venue:
                raise ValueError('cross-venue shift')
            ident = row.get('id')
            if not isinstance(ident, str) or not ident.strip() or ident in indexed:
                raise ValueError('duplicate or invalid shift id')
            a, b = row.get('start_utc'), row.get('end_utc')
            if any(not isinstance(t, datetime) or t.tzinfo is None or t.utcoffset() is None for t in (a, b)):
                raise ValueError('aware timestamps required')
            if a >= b:
                raise ValueError('invalid interval')
            if any(not isinstance(row.get(k), str) or not row[k].strip() for k in ('staff_id', 'station')):
                raise ValueError('missing assignment')
            indexed[ident] = (row['staff_id'], row['station'], a.astimezone(timezone.utc).isoformat(), b.astimezone(timezone.utc).isoformat())
        return revision, indexed

    old_revision, old = index(before)
    new_revision, new = index(after)
    if new_revision <= old_revision:
        raise ValueError('new revision must advance')
    added = sorted(new.keys() - old.keys())
    removed = sorted(old.keys() - new.keys())
    changed = sorted(k for k in old.keys() & new.keys() if old[k] != new[k])
    return {'venue_id': venue, 'from_revision': old_revision, 'to_revision': new_revision,
            'added_shift_ids': added, 'removed_shift_ids': removed, 'changed_shift_ids': changed,
            'source': 'scheduled_shifts_only', 'actual_presence': 'unknown', 'published': False}
