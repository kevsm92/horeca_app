import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {nextExampleDaySelection} from '../src/fictionalOrderPattern.js';

test('manager chart table exposes keyboard-accessible day selection synchronized with bars',()=>{
  const source=readFileSync(fileURLToPath(new URL('../src/ManagerOverview.jsx',import.meta.url)),'utf8');
  const table=source.split('<table>')[1]?.split('</table>')[0];
  assert.ok(table,'Illustrative data table must exist');
  assert.match(table,/aria-pressed=\{selectedExampleDay===day\}/);
  assert.match(table,/onClick=\{\(\)=>setSelectedExampleDay\(previous=>nextExampleDaySelection\(previous,day\)\)\}/);
  assert.match(table,/fictional example orders/);
  assert.equal(nextExampleDaySelection(null,'Tue'),'Tue');
  assert.equal(nextExampleDaySelection('Tue','Tue'),null);
});
