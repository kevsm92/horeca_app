/** Dormant v1 Python manager roster snapshot validator; endpoint is proposed, not implemented. */
export class RosterSnapshotContractError extends Error {
  constructor() { super('Invalid Python manager roster snapshot.'); this.name='RosterSnapshotContractError'; }
}
const validDate = value => typeof value==='string' && /^\d{4}-\d{2}-\d{2}$/.test(value) && !Number.isNaN(Date.parse(value+'T00:00:00Z')) && new Date(value+'T00:00:00Z').toISOString().slice(0,10)===value;
const instant = value => typeof value==='string' && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(value) && Number.isFinite(Date.parse(value));
const text = value => typeof value==='string' && value.trim().length>0;
const unique = values => new Set(values).size===values.length;
const invalid = () => { throw new RosterSnapshotContractError(); };
export function parseManagerRosterSnapshot(payload,requestedWeek) {
  if (!payload || typeof payload!=='object' || Array.isArray(payload) || payload.schema_version!==1 ||
    !validDate(payload.week_start) || payload.week_start!==requestedWeek ||
    new Date(payload.week_start+'T00:00:00Z').getUTCDay()!==1 ||
    !text(payload.venue_timezone) || !instant(payload.generated_at) ||
    !['synthetic','verified'].includes(payload.source) ||
    !Number.isSafeInteger(payload.revision) || payload.revision<0 ||
    !Array.isArray(payload.staff) || !Array.isArray(payload.shifts) ||
    !payload.attendance || typeof payload.attendance!=='object') invalid();
  try { new Intl.DateTimeFormat('en',{timeZone:payload.venue_timezone}); } catch { invalid(); }
  const staffIds=payload.staff.map(p=>p?.id);
  if (!unique(staffIds) || payload.staff.some(p=>!text(p?.id)||!text(p.display_name)||!text(p.role))) invalid();
  const shiftIds=payload.shifts.map(s=>s?.id);
  if (!unique(shiftIds) || payload.shifts.some(s=>!text(s?.id)||!staffIds.includes(s.staff_id)||
    !text(s.station_id)||!instant(s.starts_at)||!instant(s.ends_at)||
    Date.parse(s.ends_at)<=Date.parse(s.starts_at)||!['draft','published'].includes(s.status))) invalid();
  const attendance=payload.attendance;
  if (!['available','unavailable'].includes(attendance.availability)) invalid();
  const present=attendance.clocked_in_staff_ids;
  if (attendance.availability==='unavailable' && present!==null) invalid();
  if (attendance.availability==='available' && (!Array.isArray(present)||!unique(present)||
    present.some(id=>!staffIds.includes(id)))) invalid();
  // Privacy projection: do not retain unexpected staff or shift fields.
  return Object.freeze({
    schema_version:1,venue_timezone:payload.venue_timezone,week_start:payload.week_start,
    generated_at:payload.generated_at,source:payload.source,revision:payload.revision,
    staff:Object.freeze(payload.staff.map(p=>Object.freeze({id:p.id,display_name:p.display_name,role:p.role}))),
    shifts:Object.freeze(payload.shifts.map(s=>Object.freeze({id:s.id,staff_id:s.staff_id,
      station_id:s.station_id,starts_at:s.starts_at,ends_at:s.ends_at,status:s.status}))),
    attendance:Object.freeze({availability:attendance.availability,
      clocked_in_staff_ids:present===null?null:Object.freeze([...present])})
  });
}
