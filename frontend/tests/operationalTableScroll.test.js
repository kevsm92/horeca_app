import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

const component = readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx', import.meta.url)), 'utf8');
const styles = readFileSync(fileURLToPath(new URL('../src/weeklySchedule.css', import.meta.url)), 'utf8');

test('five-column operational availability table has a labelled keyboard-scrollable region', () => {
  assert.match(component, /className="roster-operational-table-scroll" role="region" aria-label="Operational data availability table, scroll horizontally if needed" tabIndex=\{0\}/);
  assert.match(component, /<table aria-describedby="roster-operational-availability-note">/);
  assert.match(component, /<\/table>\s*<\/div>\s*<\/details>/);
  assert.match(component, /Unavailable does not mean zero/);
});

test('operational table retains readable columns at narrow widths and visible keyboard focus', () => {
  assert.match(styles, /\.roster-operational-table-scroll\{[^}]*overflow-x:auto/);
  assert.match(styles, /\.roster-operational-table-scroll table\{min-width:690px;\}/);
  assert.match(styles, /\.roster-operational-table-scroll:focus-visible\{outline:3px/);
  assert.match(styles, /@media\(forced-colors:active\)\{\.roster-operational-table-scroll:focus-visible\{outline-color:Highlight;\}\}/);
});
