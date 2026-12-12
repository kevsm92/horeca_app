import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';

test('Today navigation uses the refreshed current date and announces it accessibly',()=>{
  const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
  assert.match(source,/aria-label=\{\`Go to today \(\$\{today\}\)\`\}/);
  assert.match(source,/onClick=\{\(\)=>chooseDate\(today\)\}/);
});
