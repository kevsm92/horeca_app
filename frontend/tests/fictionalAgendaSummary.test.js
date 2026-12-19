import test from 'node:test';
import assert from 'node:assert/strict';
import {fictionalAgendaSummary} from '../src/fictionalAgendaSummary.js';

test('counts scheduled fictional shifts separately from unpublished drafts', () => {
  const roster=[{shifts:[{time:'09:00'},null,null,null,null,null,null]},{shifts:[null,null,null,null,null,null,null]}];
  const drafts=[{date:'2026-11-23'},{date:'2026-11-23'},{date:'2026-11-24'}];
  assert.deepEqual(fictionalAgendaSummary(roster,drafts,0,'2026-11-23'),{planned:1,unpublished:2});
  assert.deepEqual(fictionalAgendaSummary(roster,drafts,1,'2026-11-24'),{planned:0,unpublished:1});
  assert.equal(drafts.length,3);
});
test('missing fixture is unavailable, not zero actual staffing', () => {
  assert.deepEqual(fictionalAgendaSummary(null,[{date:'2026-12-01'}],1,'2026-12-01'),{planned:null,unpublished:1});
});
test('rejects malformed roster and selection', () => {
  assert.throws(()=>fictionalAgendaSummary([],[],7,'2026-11-23'),TypeError);
  assert.throws(()=>fictionalAgendaSummary([{shifts:[]}],[],0,'2026-11-23'),TypeError);
  assert.throws(()=>fictionalAgendaSummary([],null,0,'2026-11-23'),TypeError);
});
