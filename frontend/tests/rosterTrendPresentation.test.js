import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

// Source-level presentation guard; browser rendering and Vite build still require separate verification.
const component = readFileSync(new URL('../src/WeeklySchedule.jsx', import.meta.url), 'utf8');
const css = readFileSync(new URL('../src/weeklySchedule.css', import.meta.url), 'utf8');

test('planned and unpublished bars have separate denominators and missing plans are not zero', () => {
  assert.match(component, /maxDailyCount/);
  assert.match(component, /maxUnpublishedCount = Math\.max\(1, \.\.\.chartRows\.map\(row => row\.unpublished\)\)/);
  assert.match(component, /count===null\?<span className="roster-trend-missing">\?<\/span>/);
  assert.match(component, /count\/maxDailyCount\*100/);
  assert.match(component, /unpublished\/maxUnpublishedCount\*100/);
});

test('both chart series are labelled as fictional and are accessible as text', () => {
  assert.match(component, /Each series has its own scale/);
  assert.match(component, /aria-label=\{\x60\$\{day\.day\}/);
  assert.match(component, /<th scope="col">Unpublished drafts<\/th>/);
  assert.match(component, /roster-trend-pair" aria-hidden="true"/);
  assert.match(css, /\.roster-trend-unpublished\{/);
  assert.match(css, /@media\(forced-colors:active\)\{\.roster-trend-unpublished/);
});
