/** Synthetic browser-memory shift drafts. No server persistence, authorization or schedule validation. */
const datePattern=/^\d{4}-\d{2}-\d{2}$/;
const timePattern=/^([01]\d|2[0-3]):[0-5]\d$/;
export function createDemoShiftDraft(input,people,existing=[]){
  if(!input||typeof input!=='object')throw new TypeError('Missing shift draft');
  const {personId,date,start,end}=input;
  if(typeof date!=='string'||!datePattern.test(date))throw new TypeError('Choose a valid date');
  const parsed=new Date(date+'T12:00:00Z');
  if(!Number.isFinite(parsed.getTime())||parsed.toISOString().slice(0,10)!==date)throw new TypeError('Choose a valid date');
  if(!timePattern.test(start)||!timePattern.test(end)||start===end)throw new TypeError('Choose distinct valid start and end times');
  const person=Array.isArray(people)&&people.find(p=>p.id===personId);
  if(!person)throw new TypeError('Select a fictional employee');
  if(existing.some(d=>d.personId===personId&&d.date===date&&d.start===start&&d.end===end))throw new TypeError('Identical draft already exists');
  const id=[personId,date,start,end].join(':');
  return {id,personId,personName:person.name,date,start,end,overnight:end<start,source:'synthetic-draft'};
}

/** Atomically replace a browser-only draft after validating against other drafts. */
export function replaceDemoShiftDraft(drafts,id,input,people){
  if(!Array.isArray(drafts)||typeof id!=='string')throw new TypeError('Invalid draft selection');
  const index=drafts.findIndex(d=>d.id===id);
  if(index<0)throw new TypeError('Draft no longer exists');
  const updated=createDemoShiftDraft(input,people,drafts.filter(d=>d.id!==id));
  return drafts.map((draft,i)=>i===index?updated:draft);
}

/**
 * Browser-only review aid: find overlapping synthetic drafts for the same
 * fictional employee, including shifts crossing midnight. This is NOT a
 * scheduling approval, server conflict check, or authorization decision.
 * Intervals are half-open: a shift ending at 12:00 does not conflict with
 * one beginning at 12:00.
 */
export function overlappingDemoDraftPairs(drafts) {
  if (!Array.isArray(drafts)) throw new TypeError('Expected fictional shift drafts');
  const intervals = drafts.map(draft => {
    if (!draft || typeof draft.personId !== 'string' || !datePattern.test(draft.date) ||
        !timePattern.test(draft.start) || !timePattern.test(draft.end) ||
        draft.start === draft.end) throw new TypeError('Invalid fictional shift draft');
    const start = Date.parse(draft.date + 'T' + draft.start + ':00Z');
    if (!Number.isFinite(start) || new Date(start).toISOString().slice(0, 10) !== draft.date)
      throw new TypeError('Invalid fictional shift date');
    const duration = ((Number(draft.end.slice(0, 2)) * 60 + Number(draft.end.slice(3))) -
      (Number(draft.start.slice(0, 2)) * 60 + Number(draft.start.slice(3))) + 1440) % 1440;
    return {draft, start, end: start + duration * 60_000};
  });
  const overlaps = [];
  for (let i = 0; i < intervals.length; i++) {
    for (let j = i + 1; j < intervals.length; j++) {
      const a = intervals[i], b = intervals[j];
      if (a.draft.personId === b.draft.personId && a.start < b.end && b.start < a.end)
        overlaps.push([a.draft.id, b.draft.id]);
    }
  }
  return overlaps;
}
