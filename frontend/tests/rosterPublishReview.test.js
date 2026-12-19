import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const source = readFileSync(new URL('../src/WeeklySchedule.jsx', import.meta.url), 'utf8');
const css = readFileSync(new URL('../src/weeklySchedule.css', import.meta.url), 'utf8');

test('roster offers an explicit review step without enabling unverified Python writes', () => {
  assert.match(source, /aria-labelledby="roster-publish-title"/);
  assert.match(source, /drafts\.length===0\?'No unpublished fictional shift drafts to review\.'/);
  assert.match(source, /Publish shifts \(unavailable\)<\/button>/);
  assert.match(source, /<button type="button" disabled aria-describedby="roster-publish-reason">/);
  assert.match(source, /authenticated, venue-scoped Python scheduling write API/);
  assert.match(source, /Nothing here is sent to a server/);
});

test('publish explanation remains visible and disabled action has high contrast treatment', () => {
  assert.match(source, /<p id="roster-publish-reason">Publishing is disabled/);
  assert.match(css, /\.roster-publish-review button:disabled/);
  assert.match(css, /@media\(forced-colors:active\)\{\.roster-publish-review/);
});
