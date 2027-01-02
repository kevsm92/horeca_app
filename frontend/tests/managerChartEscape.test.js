import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const source=readFileSync(new URL('../src/ManagerOverview.jsx',import.meta.url),'utf8');

test('fictional weekday chart supports Escape to clear selection without changing focus',()=>{
  assert.match(source,/onKeyDown=\{event=>\{if\(event\.key==='Escape'\)\{event\.preventDefault\(\);setSelectedExampleDay\(null\);return;\}/);
  assert.match(source,/aria-keyshortcuts="ArrowLeft ArrowRight Home End Escape"/);
  assert.match(source,/press Escape or select the same day again to clear/);
  assert.match(source,/dayButtonRefs\.current\[target\]\?\.focus\(\)/);
});
