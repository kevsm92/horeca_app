import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const jsx = readFileSync(new URL('../src/WeeklySchedule.jsx', import.meta.url), 'utf8');

test('roster refreshes venue-local Today highlight while browser tab stays open', () => {
  assert.match(jsx, /const \[today,setToday\] = useState\(\(\) => initialRosterDate\(\)\)/);
  assert.match(jsx, /const refreshToday = \(\) => setToday\(initialRosterDate\(\)\)/);
  assert.match(jsx, /window\.setInterval\(refreshToday, 60_000\)/);
  assert.match(jsx, /document\.addEventListener\('visibilitychange', onVisibilityChange\)/);
  assert.match(jsx, /if \(!document\.hidden\) refreshToday\(\)/);
});

test('roster releases its date refresh resources when unmounted', () => {
  assert.match(jsx, /window\.clearInterval\(intervalId\)/);
  assert.match(jsx, /document\.removeEventListener\('visibilitychange', onVisibilityChange\)/);
});

test('Today action still computes the venue-local date on demand', () => {
  assert.match(jsx, /onClick=\{\(\)=>chooseDate\(initialRosterDate\(\)\)\}>Today<\/button>/);
});
