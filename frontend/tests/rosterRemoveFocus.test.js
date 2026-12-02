import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const source = readFileSync(new URL('../src/WeeklySchedule.jsx', import.meta.url), 'utf8');

test('removing a fictional roster draft restores keyboard focus to the persistent create control', () => {
  const removeButton = source.match(/aria-label=\\{'Remove draft for '[\\s\\S]*?<\\/button>/)?.[0];
  assert.ok(removeButton, 'expected a draft removal control');
  assert.match(removeButton, /setDrafts\\(old=>old\\.filter\\(d=>d\\.id!==draft\\.id\\)\\)/);
  assert.match(removeButton, /draftTriggerRef\\.current\\?\\.focus\\(\\)/);
});
