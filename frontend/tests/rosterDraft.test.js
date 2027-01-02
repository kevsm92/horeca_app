import test from 'node:test';
import assert from 'node:assert/strict';
import {createDemoShiftDraft} from '../src/rosterDraft.js';
const staff=[{id:'sofia',name:'Sofia'}];
const valid={personId:'sofia',date:'2026-11-27',start:'09:00',end:'17:00'};
test('creates explicitly synthetic unsaved draft',()=>{
 const d=createDemoShiftDraft(valid,staff);
 assert.equal(d.source,'synthetic-draft');assert.equal(d.personName,'Sofia');assert.equal(d.overnight,false);
});
test('overnight drafts remain visibly flagged',()=>{
 assert.equal(createDemoShiftDraft({...valid,start:'22:00',end:'02:00'},staff).overnight,true);
});
test('invalid dates, times, employees and zero-duration drafts rejected',()=>{
 for(const changes of [{date:'2026-02-30'},{start:'25:00'},{end:'09:00',start:'09:00'},{personId:'unknown'}])
  assert.throws(()=>createDemoShiftDraft({...valid,...changes},staff),TypeError);
});
test('duplicate draft is rejected but distinct time remains possible',()=>{
 const first=createDemoShiftDraft(valid,staff);
 assert.throws(()=>createDemoShiftDraft(valid,staff,[first]),/Identical draft/);
 assert.doesNotThrow(()=>createDemoShiftDraft({...valid,start:'10:00'},staff,[first]));
});

// Lightweight source regression for the accessible week-scoped draft indicator.
test('weekly roster labels browser-only drafts for the selected week',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/const weekDrafts = drafts\.filter\(draft=>days\.some\(day=>day\.key===draft\.date\)\)/);
 assert.match(source,/role="status" aria-live="polite"[^>]*>\{weekDrafts\.length\} unsaved fictional/);
 assert.match(source,/this week · not published/);
});

test('successful draft submission navigates to the draft week without publishing',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/chooseDate\(input\.date\);setView\('grid'\);setExpandedShift\(null\);setDraftError\(''\)/);
 assert.match(source,/setDraftNotice\('Fictional shift draft added in this browser only\. Nothing was published\.'\)/);
 assert.match(source,/setDraftNotice\('Fictional shift draft updated in this browser only\. Nothing was published\.'\)/);
});

test('daily agenda can duplicate an unsaved draft without publishing',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/Duplicate unsaved draft for /);
 assert.match(source,/from daily agenda/);
 assert.match(source,/setCopyDraft\(\{\.\.\.draft,id:"copy:"\+draft\.id\}\);setDraftOpen\(true\)/);
 assert.match(source,/Change the date or time before adding this duplicate draft\./);
});

test('weekly grid offers draft duplication with unpublished preview guidance',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/Duplicate unsaved draft for '\+draft\.personName\+' on '\+draft\.date\+' from weekly grid'/);
 assert.match(source,/setCopyDraft\(\{\.\.\.draft,id:'copy:'\+draft\.id\}\);setDraftOpen\(true\)/);
 assert.match(source,/Change the date or time before adding this duplicate draft\./);
 assert.match(source,/Local preview only — not published or saved to a server\./);
});

test('draft editor focuses its heading and offers cancellation for new as well as edited drafts',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/useEffect\(\(\)=>\{if\(draftOpen\)draftHeadingRef\.current\?\.focus\(\);\},\[draftOpen,editingDraftId,copyDraft\]\)/);
 assert.match(source,/<h3 ref=\{draftHeadingRef\} tabIndex=\{-1\}>/);
 assert.match(source,/<button type="button" onClick=\{\(\)=>\{setEditingDraftId\(null\);setCopyDraft\(null\);setDraftOpen\(false\);setDraftError\(''\);draftTriggerRef\.current\?\.focus\(\);\}\}>Cancel draft form<\/button>/);
});

test('successful synthetic draft creation closes the editor and navigates to its week',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/const draft=createDemoShiftDraft\(input,demoRoster\(DEMO_WEEK\),drafts\);setDrafts\(old=>\[\.\.\.old,draft\]\);setCopyDraft\(null\);setDraftOpen\(false\)/);
 assert.doesNotMatch(source,/event\.currentTarget\.reset\(\)/);
 assert.match(source,/chooseDate\(input\.date\);setView\('grid'\)/);
 assert.match(source,/Nothing was published\./);
});

test('agenda offers keyboard-operable week-day selection with today and selected-date distinction',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 const css=readFileSync(fileURLToPath(new URL('../src/weeklySchedule.css',import.meta.url)),'utf8');
 assert.match(source,/view==='agenda' && <nav className="roster-agenda-days" aria-label="Choose agenda day"/);
 assert.match(source,/days\.map\(day=><button key=\{day\.key\} type="button" aria-current=\{day\.key===today\?'date':undefined\} aria-pressed=\{day\.key===selectedDate\}/);
 assert.match(source,/onClick=\{\(\)=>chooseDate\(day\.key\)\}/);
 assert.match(source,/day\.key===today&&<span className="roster-agenda-today-label">Today<\/span>/);
 assert.match(css,/\.roster-agenda-days button:focus-visible/);
 assert.match(css,/@media\(max-width:700px\)\{\.roster-agenda-days\{grid-template-columns:repeat\(4/);
});

test('agenda day selector discloses unpublished draft counts without implying published shifts',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/drafts\.some\(draft=>draft\.date===day\.key\)/);
 assert.match(source,/drafts\.filter\(draft=>draft\.date===day\.key\)\.length\} unpublished /);
 assert.match(source,/===1\?'draft':'drafts'/);
 assert.match(source,/aria-current=\{day\.key===today\?'date':undefined\} aria-pressed=\{day\.key===selectedDate\}/);
});

test('daily trend excludes unpublished drafts and distinguishes unavailable weeks',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 const css=readFileSync(fileURLToPath(new URL('../src/weeklySchedule.css',import.meta.url)),'utf8');
 assert.match(source,/const scheduledByDay = roster \? days\.map\(\(day,i\)=>\(\{day,count:roster\.filter\(person=>Boolean\(person\.shifts\[i\]\)\)\.length\}\)\) : null/);
 assert.match(source,/Unpublished drafts excluded/);
 assert.match(source,/Unavailable — no fictional roster for this week/);
 assert.match(source,/Not attendance, worked hours or live staffing/);
 assert.match(css,/\.roster-trend-bars\{display:grid/);
});

test('fictional trend offers accessible day-to-agenda navigation without implying live staffing',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 const css=readFileSync(fileURLToPath(new URL('../src/weeklySchedule.css',import.meta.url)),'utf8');
 assert.match(source,/className=\{"roster-trend-day"\+\(day\.key===today\?" roster-trend-today":""\)\}/);
 assert.match(source,/fictional planned \$\{count===1\?'shift':'shifts'\}\. View daily agenda\./);
 assert.match(source,/onClick=\{\(\)=>\{chooseDate\(day\.key\);setView\('agenda'\);\}\}/);
 assert.match(source,/aria-current=\{day\.key===today\?'date':undefined\} aria-pressed=\{day\.key===selectedDate\}/);
 assert.match(css,/\.roster-trend-day:focus-visible/);
 assert.match(css,/\.roster-trend-day\[aria-current=date\]/);
});

test('removing a source draft closes either copy editor and clears stale guidance',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/copyDraft\?\.id==='copy:'\+draft\.id\|\|copyDraft\?\.id==='copy-next:'\+draft\.id/);
 assert.match(source,/copyDraft\?\.id==='copy-next:'\+draft\.id\)\{setCopyDraft\(null\);setDraftOpen\(false\);setDraftError\(''\);\}/);
});

test('agenda and weekly grid expose next-week copy as an unpublished draft preview',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 for(const view of ['daily agenda','weekly grid']){
   assert.ok(source.includes('to next week from '+view));
 }
 assert.equal((source.match(/date:shiftWeek\(draft\.date,1\)/g)||[]).length,3);
 assert.equal((source.match(/Review the next-week date and shift times before adding this unpublished fictional draft\./g)||[]).length,3);
 assert.match(source,/Copy to next week<\/button>/);
});

test('clearing synthetic drafts offers a reversible browser-only snapshot',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/const \[clearedDrafts,setClearedDrafts\] = useState\(null\)/);
 assert.match(source,/setClearedDrafts\(drafts\);setDrafts\(\[\]\)/);
 assert.match(source,/clearedDrafts\?\.length>0&&<div className="roster-undo-clear" role="status">/);
 assert.match(source,/setDrafts\(clearedDrafts\);setClearedDrafts\(null\)/);
 assert.match(source,/Undo clear drafts<\/button>/);
 assert.match(source,/Nothing was published\./);
});

test('subsequent draft mutations invalidate a previous clear-undo snapshot',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/const updatedDrafts=replaceDemoShiftDraft\(drafts,editingDraft\.id,input,demoRoster\(DEMO_WEEK\)\);setDrafts\(updatedDrafts\);setClearedDrafts\(null\)/);
 assert.match(source,/setDrafts\(old=>\[\.\.\.old,draft\]\);setClearedDrafts\(null\)/);
 assert.match(source,/setDrafts\(old=>old\.filter\(d=>d\.id!==draft\.id\)\);setClearedDrafts\(null\)/);
});

test('publishing review lists fictional drafts chronologically without enabling a write',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/drafts\.length>0&&<details className="roster-publish-details">/);
 assert.match(source,/sortedDemoReviewDrafts\(matchingReviewDrafts\)\.map\(draft=>/);
 assert.match(source,/<time dateTime=\{draft\.date\}>/);
 assert.match(source,/This browser-only review is not a conflict check or approval/);
 assert.match(source,/<button type="button" disabled aria-describedby="roster-publish-reason">Publish shifts \(unavailable\)<\/button>/);
});

test('publishing review offers accessible navigation and editing for each unpublished draft',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/View \$\{draft\.personName\} draft on \$\{draft\.date\} in daily agenda/);
 assert.match(source,/chooseDate\(draft\.date\);setView\("agenda"\);setExpandedShift\(null\)/);
 assert.match(source,/Edit \$\{draft\.personName\} draft on \$\{draft\.date\} from publishing review/);
 assert.match(source,/chooseDate\(draft\.date\);setEditingDraftId\(draft\.id\);setCopyDraft\(null\);setDraftOpen\(true\);setDraftError\(""\)/);
 assert.match(source,/Publish shifts \(unavailable\)/);
});


test('publishing review can navigate to the draft week grid without publishing',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/View \$\{draft\.personName\} draft on \$\{draft\.date\} in weekly grid/);
 assert.match(source,/chooseDate\(draft\.date\);setView\("grid"\);setExpandedShift\(null\)/);
 assert.match(source,/View week<\/button>/);
 assert.match(source,/Publish shifts \(unavailable\)/);
});


test('publishing review can duplicate or copy a fictional draft to next week without publishing',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/Duplicate \$\{draft\.personName\} draft on \$\{draft\.date\} from publishing review/);
 assert.match(source,/chooseDate\(draft\.date\);setEditingDraftId\(null\);setCopyDraft\(\{\.\.\.draft,id:"copy:"\+draft\.id\}\);setDraftOpen\(true\)/);
 assert.match(source,/Copy \$\{draft\.personName\} draft on \$\{draft\.date\} to next week from publishing review/);
 assert.match(source,/const nextDate=shiftWeek\(draft\.date,1\);chooseDate\(nextDate\)/);
 assert.match(source,/setCopyDraft\(\{\.\.\.draft,id:"copy-next:"\+draft\.id,date:nextDate\}\)/);
 assert.match(source,/Review the next-week date and shift times before adding this unpublished fictional draft/);
 assert.match(source,/Publish shifts \(unavailable\)/);
});

test('publishing review filters only browser-memory drafts with an accessible empty result',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/const \[reviewQuery,setReviewQuery\] = useState\(""/);
 assert.match(source,/const matchingReviewDrafts = drafts\.filter/);
 assert.match(source,/type="search" value=\{reviewQuery\}/);
 assert.match(source,/aria-controls="roster-review-list"/);
 assert.match(source,/matchingReviewDrafts\.length===0/);
 assert.match(source,/No unpublished drafts match the selected search and week filters/);
 assert.match(source,/reviewQuery&&<button type="button"/);
 assert.match(source,/aria-label="Clear unpublished draft filter"/);
 assert.match(source,/Clear filter<\/button>/);
 assert.match(source,/sortedDemoReviewDrafts\(matchingReviewDrafts\)\.map/);
 assert.match(source,/Publish shifts \(unavailable\)/);
});

test('clearing fictional drafts also resets stale publishing-review search',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/setClearedDrafts\(drafts\);setDrafts\(\[\]\);setReviewQuery\(''\);setDraftNotice\('All fictional shift drafts cleared/);
 assert.match(source,/setDrafts\(clearedDrafts\);setClearedDrafts\(null\)/);
});


test('copy-to-next-week draft actions synchronize calendar selection without publishing',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 // The unpublished-draft list, daily agenda and weekly grid share this navigation.
 assert.equal((source.match(/chooseDate\(shiftWeek\(draft\.date,1\)\);setEditingDraftId\(null\);setCopyDraft\(/g)||[]).length,3);
 assert.match(source,/const nextDate=shiftWeek\(draft\.date,1\);chooseDate\(nextDate\)/);
 assert.match(source,/Publish shifts \(unavailable\)/);
});

test('publishing review can scope fictional drafts to the selected calendar week',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 const css=readFileSync(fileURLToPath(new URL('../src/weeklySchedule.css',import.meta.url)),'utf8');
 assert.match(source,/reviewCurrentWeekOnly,setReviewCurrentWeekOnly/);
 assert.match(source,/!reviewCurrentWeekOnly \|\| days\.some\(day=>day\.key===draft\.date\)/);
 assert.match(source,/const matchingReviewDrafts = drafts\.filter\(draft=>\(!reviewCurrentWeekOnly \|\| days\.some\(day=>day\.key===draft\.date\)\) &&/);
 assert.match(source,/type="checkbox" checked=\{reviewCurrentWeekOnly\}/);
 assert.match(source,/onChange=\{event=>setReviewCurrentWeekOnly\(event\.target\.checked\)\}/);
 assert.match(source,/Only show drafts in selected week/);
 assert.match(source,/in selected week/);
 assert.match(source,/Clear the search or turn off the week filter/);
 assert.match(css,/\.roster-review-week-toggle input:focus-visible/);
 assert.match(source,/Publish shifts \(unavailable\)/);
});


test('invalid edited drafts are validated synchronously before React state mutation',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/try\{const input=Object\.fromEntries\(fields\);if\(editingDraft\)\{const updatedDrafts=replaceDemoShiftDraft/);
 assert.match(source,/setDrafts\(updatedDrafts\)/);
 assert.doesNotMatch(source,/setDrafts\(old=>replaceDemoShiftDraft/);
 assert.match(source,/catch\(error\)\{setDraftError\(error\.message\);setDraftNotice\(''\);\}/);
});


test('draft editor closes with Escape and returns keyboard focus to its opener',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/const draftTriggerRef = useRef\(null\)/);
 assert.match(source,/ref=\{draftTriggerRef\} type="button" className="roster-action"/);
 assert.match(source,/onKeyDown=\{event=>\{if\(event\.key==="Escape"\)\{event\.preventDefault\(\);setEditingDraftId\(null\);setCopyDraft\(null\);setDraftOpen\(false\);setDraftError\(""\);draftTriggerRef\.current\?\.focus\(\);\}\}\}/);
 assert.match(source,/draftTriggerRef\.current\?\.focus\(\);\}\}>Cancel draft form/);
});


test('successful fictional draft save returns focus without enabling publishing',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/chooseDate\(input\.date\);setView\('grid'\);setExpandedShift\(null\);setDraftError\(''\);draftTriggerRef\.current\?\.focus\(\)/);
 assert.match(source,/Publish shifts \(unavailable\)/);
 assert.match(source,/Nothing was published\./);
});


test('unpublished draft list surfaces possible overlaps without claiming schedule validation',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/overlappingDraftIds\.has\(draft\.id\)&&<strong className="roster-draft-overlap">/);
 assert.match(source,/Possible overlap with another unpublished fictional draft for this employee/);
 assert.match(source,/Publishing is disabled\. An authenticated, venue-scoped Python scheduling write API/);
});

test('publishing review can isolate possible overlaps without treating drafts as published',async()=>{
 const {readFile}=await import('node:fs/promises');
 const source=await readFile(new URL('../src/WeeklySchedule.jsx',import.meta.url),'utf8');
 assert.match(source,/const \[reviewOverlapsOnly,setReviewOverlapsOnly\] = useState\(false\)/);
 assert.match(source,/!reviewOverlapsOnly \|\| overlappingDraftIds\.has\(draft\.id\)/);
 assert.match(source,/checked=\{reviewOverlapsOnly\}/);
 assert.match(source,/Only show possible overlapping fictional drafts/);
 assert.match(source,/setReviewOverlapsOnly\(false\)/);
 assert.match(source,/Publish shifts \(unavailable\)/);
});

test('overlapping unpublished drafts are disclosed in both agenda and weekly grid',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 const warning=/overlappingDraftIds\.has\(draft\.id\)&&<strong className="roster-draft-overlap">/g;
 assert.equal([...source.matchAll(warning)].length,3,'draft list, agenda and grid each expose warnings');
 assert.match(source,/Unsaved fictional draft — not published<\/small>\{overlappingDraftIds\.has\(draft\.id\)/);
 assert.match(source,/Unsaved fictional draft · not published<\/small>\{overlappingDraftIds\.has\(draft\.id\)/);
 assert.match(source,/Possible overlap with another unpublished fictional draft for this employee/);
});


test('publishing review summarizes overlap pairs with navigation to both affected days',async()=>{
 const {readFileSync}=await import('node:fs');
 const {fileURLToPath}=await import('node:url');
 const source=readFileSync(fileURLToPath(new URL('../src/WeeklySchedule.jsx',import.meta.url)),'utf8');
 assert.match(source,/draftOverlapPairs\.length>0&&<div className="roster-conflict-summary" role="status" aria-live="polite">/);
 assert.match(source,/draftOverlapPairs\.map\(\(\[firstId,secondId\]\)=>/);
 assert.match(source,/View first day<\/button>/);
 assert.match(source,/View second day<\/button>/);
 assert.match(source,/browser-only review warnings for unpublished drafts/);
 assert.match(source,/do not establish an invalid schedule or replace Python validation/);
});
