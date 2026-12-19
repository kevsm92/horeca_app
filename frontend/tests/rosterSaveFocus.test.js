import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

const source = readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx', import.meta.url)), 'utf8');

test('saving a fictional roster draft restores keyboard focus after closing its editor', () => {
  assert.match(source, /chooseDate\(input\.date\);setView\('grid'\);setExpandedShift\(null\);setDraftError\(''\);draftTriggerRef\.current\?\.focus\(\)/);
  assert.match(source, /ref=\{draftTriggerRef\}/);
  assert.match(source, /Local preview only — not published or saved to a server/);
  assert.match(source, /Publish shifts \(unavailable\)/);
});
