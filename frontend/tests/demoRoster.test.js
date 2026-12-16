import test from 'node:test';
import assert from 'node:assert/strict';
import {DEMO_WEEK,shiftWeek,weekDays,demoRoster,initialRosterDate,weekForDate,weekRangeLabel,shiftRosterDay,isoWeekForDate,mondayForIsoWeek} from '../src/demoRoster.js';

test('week navigation handles month/year boundaries and returns seven consecutive dates',()=>{
  assert.equal(shiftWeek(DEMO_WEEK,1),'2026-11-30');
  assert.equal(shiftWeek('2026-12-28',1),'2027-01-04');
  assert.equal(shiftWeek('2026-03-30',-1),'2026-03-23');
  const days=weekDays('2026-12-28');
  assert.equal(days.length,7);
  assert.deepEqual(days.map(d=>d.key),['2026-12-28','2026-12-29','2026-12-30','2026-12-31','2027-01-01','2027-01-02','2027-01-03']);
});
test('roster preserves staff identity and explicitly distinguishes scheduled and off cells',()=>{
  const rows=demoRoster(DEMO_WEEK);
  assert.equal(new Set(rows.map(r=>r.id)).size,4);
  assert.ok(rows.every(r=>r.shifts.length===7&&r.shifts.filter(Boolean).length===5));
  assert.equal(rows[0].shifts[2],null);
  assert.equal(rows[0].shifts[0].time,'11:00–19:00');
  assert.ok(rows.flatMap(r=>r.shifts).filter(Boolean).every(s=>Object.keys(s).length===1));
});
test('second demo week is distinct and unknown weeks are not falsely marked off',()=>{
  const rows=demoRoster(shiftWeek(DEMO_WEEK,1));
  assert.ok(rows[2].shifts.some(s=>s?.time.includes('(+1 day)')));
  assert.notDeepEqual(rows,demoRoster(DEMO_WEEK));
  assert.equal(demoRoster(shiftWeek(DEMO_WEEK,-1)),null);
  assert.equal(demoRoster(shiftWeek(DEMO_WEEK,2)),null);
});
test('changing returned roster cannot mutate future snapshots',()=>{
  const rows=demoRoster(DEMO_WEEK);
  rows[0].shifts[0].time='invalid'; rows[0].name='changed';
  assert.equal(demoRoster(DEMO_WEEK)[0].shifts[0].time,'11:00–19:00');
  assert.equal(demoRoster(DEMO_WEEK)[0].name,'Sofia');
});

test('initial roster selection uses Brussels local date, including midnight and DST',()=>{
  assert.equal(initialRosterDate(new Date('2026-11-29T23:30:00Z')),'2026-11-30');
  assert.equal(weekForDate(initialRosterDate(new Date('2026-11-29T23:30:00Z'))),'2026-11-30');
  assert.equal(initialRosterDate(new Date('2026-03-29T00:30:00Z')),'2026-03-29');
  assert.equal(initialRosterDate(new Date('2026-03-29T22:30:00Z')),'2026-03-30');
  assert.equal(demoRoster('2026-12-07'),null); // No invented fixture for future weeks.
  assert.throws(()=>initialRosterDate(new Date(NaN)),TypeError);
});

test('week range labels preserve both years across New Year',()=>{
  assert.equal(weekRangeLabel(weekDays('2026-12-28')),'2026-12-28 – 2027-01-03');
  assert.equal(weekRangeLabel(weekDays('2026-11-30')),'2026-11-30 – 2026-12-06');
  assert.throws(()=>weekRangeLabel([]),TypeError);
  assert.throws(()=>weekRangeLabel([{key:'invalid'}]),TypeError);
});

test('selected-day navigation crosses week, year and Brussels DST boundaries',()=>{
  assert.equal(shiftRosterDay('2026-11-29',1),'2026-11-30');
  assert.equal(shiftRosterDay('2026-12-31',1),'2027-01-01');
  assert.equal(shiftRosterDay('2027-01-01',-1),'2026-12-31');
  assert.equal(shiftRosterDay('2026-03-29',1),'2026-03-30');
  assert.equal(shiftRosterDay('2026-10-25',-1),'2026-10-24');
  assert.equal(weekForDate(shiftRosterDay('2026-11-29',1)),'2026-11-30');
  assert.throws(()=>shiftRosterDay('2026-02-30',1),TypeError);
  assert.throws(()=>shiftRosterDay('2026-12-01',1.5),TypeError);
  assert.throws(()=>shiftRosterDay('2026-12-01',367),TypeError);
});

test('ISO week picker navigates Mondays across years and rejects nonexistent week 53',()=>{
  assert.equal(isoWeekForDate('2026-12-31'),'2026-W53');
  assert.equal(isoWeekForDate('2027-01-01'),'2026-W53');
  assert.equal(mondayForIsoWeek('2026-W53'),'2026-12-28');
  assert.equal(mondayForIsoWeek('2027-W01'),'2027-01-04');
  assert.equal(isoWeekForDate('2026-11-30'),'2026-W49');
  assert.equal(mondayForIsoWeek('2026-W49'),'2026-11-30');
  assert.throws(()=>mondayForIsoWeek('2027-W53'),TypeError);
  assert.throws(()=>mondayForIsoWeek('2026-W00'),TypeError);
  assert.throws(()=>mondayForIsoWeek('2026-W54'),TypeError);
  assert.throws(()=>mondayForIsoWeek('2026-W1'),TypeError);
});

test('current Brussels week has an explicitly fictional roster fixture',()=>{
  const week='2026-12-14';
  const rows=demoRoster(week);
  assert.equal(rows.length,4);
  assert.ok(rows.every(person=>person.shifts.length===7));
  assert.ok(rows.every(person=>person.shifts.some(Boolean)));
  assert.ok(rows.flatMap(person=>person.shifts).filter(Boolean).some(shift=>shift.time.includes('(+1 day)')));
  assert.notDeepEqual(rows,demoRoster(DEMO_WEEK));
  assert.equal(demoRoster('2026-12-07'),null);
});
test('today-based initialization lands on the current fixture without implying live staffing',()=>{
  const today=initialRosterDate(new Date('2026-12-16T12:00:00Z'));
  assert.equal(today,'2026-12-16');
  assert.equal(weekForDate(today),'2026-12-14');
  assert.ok(demoRoster(weekForDate(today)));
});
