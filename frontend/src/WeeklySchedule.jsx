import React,{useEffect,useRef,useState} from 'react';
import {DEMO_WEEK,shiftWeek,weekDays,demoRoster,weekForDate} from './demoRoster.js';
import './weeklySchedule.css';
import {rosterShiftKey,rosterShiftDescription} from './rosterShiftDetails.js';
import {createDemoShiftDraft,replaceDemoShiftDraft} from './rosterDraft.js';

export default function WeeklySchedule(){
  const [week,setWeek] = useState(DEMO_WEEK);
  const [selectedDate,setSelectedDate] = useState(DEMO_WEEK);
  const [view,setView] = useState('grid');
  const [expandedShift,setExpandedShift] = useState(null);
  const [drafts,setDrafts] = useState([]);
  const [draftOpen,setDraftOpen] = useState(false);
  const draftHeadingRef = useRef(null);
  const [editingDraftId,setEditingDraftId] = useState(null);
  const [copyDraft,setCopyDraft] = useState(null);
  useEffect(()=>{if(draftOpen)draftHeadingRef.current?.focus();},[draftOpen,editingDraftId,copyDraft]);
  const editingDraft=drafts.find(d=>d.id===editingDraftId)||null;
  const formDraft=editingDraft||copyDraft;
  const [draftError,setDraftError] = useState('');
  const [draftNotice,setDraftNotice] = useState('');
  const todayParts = Object.fromEntries(new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Brussels',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()).filter(p=>p.type!=='literal').map(p=>[p.type,p.value]));
  const today = `${todayParts.year}-${todayParts.month}-${todayParts.day}`;
  function chooseDate(value){if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return;setSelectedDate(value);setWeek(weekForDate(value));setExpandedShift(null);}
  const days = weekDays(week);
  const weekDrafts = drafts.filter(draft=>days.some(day=>day.key===draft.date));
  const roster = demoRoster(week);
  const fictionalScheduledCount = roster ? roster.reduce((count,person)=>count+person.shifts.filter(Boolean).length,0) : null;
  const scheduledByDay = roster ? days.map((day,i)=>({day,count:roster.filter(person=>Boolean(person.shifts[i])).length})) : null;
  const maxDailyCount = scheduledByDay ? Math.max(1,...scheduledByDay.map(item=>item.count)) : 1;
  return <section className="roster-panel" aria-labelledby="roster-title">
    <div className="roster-heading">
      <div><h2 id="roster-title">Weekly Schedule</h2><p>Fictional roster · Europe/Brussels · planned shifts only</p></div>
      <button type="button" className="roster-action" aria-expanded={draftOpen} aria-controls="roster-draft-form" onClick={()=>{setDraftOpen(open=>!open);setEditingDraftId(null);setCopyDraft(null);setDraftError("");}}>+ Create Demo Draft</button>
    </div>
    {draftOpen&&<form id="roster-draft-form" className="roster-draft-form" onSubmit={event=>{event.preventDefault();const fields=new FormData(event.currentTarget);try{const input=Object.fromEntries(fields);if(editingDraft){setDrafts(old=>replaceDemoShiftDraft(old,editingDraft.id,input,demoRoster(DEMO_WEEK)));setEditingDraftId(null);setCopyDraft(null);setDraftOpen(false);setDraftNotice('Fictional shift draft updated in this browser only. Nothing was published.');}else{const draft=createDemoShiftDraft(input,demoRoster(DEMO_WEEK),drafts);setDrafts(old=>[...old,draft]);setCopyDraft(null);setDraftOpen(false);setDraftNotice('Fictional shift draft added in this browser only. Nothing was published.');}chooseDate(input.date);setView('grid');setExpandedShift(null);setDraftError('');}catch(error){setDraftError(error.message);setDraftNotice('');}}}>
      <h3 ref={draftHeadingRef} tabIndex={-1}>{editingDraft?'Edit fictional shift draft':copyDraft?'Duplicate fictional shift draft':'New fictional shift draft'}</h3><p>Local preview only — not published or saved to a server.</p>
      <label>Employee<select key={formDraft?.id||"new-person"} name="personId" required defaultValue={formDraft?.personId||""}><option value="" disabled>Select fictional employee</option>{(demoRoster(DEMO_WEEK)||[]).map(person=><option value={person.id} key={person.id}>{person.name} · {person.role}</option>)}</select></label>
      <label>Date<input key={formDraft?.id||"new-date"} name="date" type="date" required defaultValue={formDraft?.date||selectedDate}/></label>
      <label>Start<input key={formDraft?.id||"new-start"} name="start" type="time" required defaultValue={formDraft?.start||"09:00"}/></label>
      <label>End<input key={formDraft?.id||"new-end"} name="end" type="time" required defaultValue={formDraft?.end||"17:00"}/></label>
      <button type="submit">{editingDraft?"Save demo changes":copyDraft?"Add duplicated demo draft":"Add demo draft"}</button><button type="button" onClick={()=>{setEditingDraftId(null);setCopyDraft(null);setDraftOpen(false);setDraftError('');}}>Cancel draft form</button>
      {draftError&&<p role="alert">{draftError}</p>}
    </form>}
    <p className="sr-only" role="status" aria-live="polite" aria-atomic="true">{draftNotice}</p>
    {drafts.length>0&&<section className="roster-drafts" aria-label="Unsaved fictional shift drafts"><h3>Unsaved demo drafts ({drafts.length})</h3><ul>{drafts.map(draft=><li key={draft.id}>{draft.personName} · {draft.date} · {draft.start}–{draft.end}{draft.overnight?' (+1 day)':''} <button type="button" aria-label={'Edit draft for '+draft.personName+' on '+draft.date} onClick={()=>{setEditingDraftId(draft.id);setCopyDraft(null);setDraftOpen(true);setDraftError("");}}>Edit</button> <button type="button" aria-label={'Duplicate draft for '+draft.personName+' on '+draft.date} onClick={()=>{setEditingDraftId(null);setCopyDraft({...draft,id:'copy:'+draft.id});setDraftOpen(true);setDraftError('Change the date or time before adding this duplicate draft.');}}>Duplicate</button> <button type="button" aria-label={'View weekly grid for '+draft.personName+' on '+draft.date} onClick={()=>{chooseDate(draft.date);setView('grid');}}>View week</button> <button type="button" aria-label={'View daily agenda for '+draft.personName+' on '+draft.date} onClick={()=>{chooseDate(draft.date);setView('agenda');}}>View day</button> <button type="button" aria-label={'Remove draft for '+draft.personName+' on '+draft.date} onClick={()=>{setDrafts(old=>old.filter(d=>d.id!==draft.id));setDraftNotice('Fictional shift draft removed from this browser only.');if(editingDraftId===draft.id){setEditingDraftId(null);setDraftOpen(false);}}if(copyDraft?.id==='copy:'+draft.id){setCopyDraft(null);setDraftOpen(false);}}}>Remove</button></li>)}</ul><button type="button" onClick={()=>{setDrafts([]);setDraftNotice('All fictional shift drafts cleared from this browser.');setEditingDraftId(null);setCopyDraft(null);setDraftOpen(false);}}>Clear demo drafts</button></section>}
    <div className="roster-controls">
      <button type="button" aria-label="Previous week" onClick={()=>{const next=shiftWeek(week,-1);setWeek(next);setSelectedDate(next);setExpandedShift(null);}}>‹</button>
      <strong role="status" aria-live="polite">{days[0].date} – {days[6].date}, {days[6].key.slice(0,4)}</strong>
      <button type="button" aria-label="Next week" onClick={()=>{const next=shiftWeek(week,1);setWeek(next);setSelectedDate(next);setExpandedShift(null);}}>›</button>
      <label className="roster-date-label" htmlFor="roster-date">Jump to date</label><input id="roster-date" type="date" value={selectedDate} onChange={e=>chooseDate(e.target.value)}/>
      <button type="button" onClick={()=>chooseDate(today)}>Today</button>
      <button type="button" onClick={()=>chooseDate(DEMO_WEEK)}>Demo week</button>
      <span className="roster-draft-count" role="status" aria-live="polite">{weekDrafts.length} unsaved fictional {weekDrafts.length===1?"draft":"drafts"} this week · not published</span>
    </div>
    <div className="roster-week-summary" aria-label="Fictional weekly staffing summary">
      <div><strong>{fictionalScheduledCount===null?'Unavailable':fictionalScheduledCount}</strong><span>Fictional scheduled shifts</span><small>{fictionalScheduledCount===null?'No example schedule for this week; actual staffing unknown.':'Example plans only · not attendance or confirmed staffing.'}</small></div>
      <div><strong>{weekDrafts.length}</strong><span>Unpublished draft shifts</span><small>Browser-only previews · not included in scheduled shifts.</small></div>
    </div>
    <section className="roster-trend" aria-label="Fictional planned shifts by day">
      <h3>Planned shifts by day</h3>
      <p>Illustrative scheduled shift counts only. Not attendance, worked hours or live staffing. Unpublished drafts excluded.</p>
      {scheduledByDay ? <div className="roster-trend-bars">{scheduledByDay.map(({day,count})=><button type="button" className="roster-trend-day" key={day.key} aria-label={`${day.day} ${day.date}: ${count} fictional planned ${count===1?'shift':'shifts'}. View daily agenda.`} aria-current={day.key===selectedDate?'date':undefined} onClick={()=>{chooseDate(day.key);setView('agenda');}}><span className="roster-trend-value">{count}</span><span className="roster-trend-track" aria-hidden="true"><span style={{height:`${count/maxDailyCount*100}%`}} /></span><span>{day.day}</span><small>{day.date}</small></button>)}</div> : <p role="status">Unavailable — no fictional roster for this week. Actual staffing is unknown.</p>}
    </section>
    <div className="roster-view-switch" role="group" aria-label="Schedule display"><button type="button" aria-pressed={view==='grid'} onClick={()=>{setView('grid');setExpandedShift(null);}}>Weekly grid</button><button type="button" aria-pressed={view==='agenda'} onClick={()=>{setView('agenda');setExpandedShift(null);}}>Daily agenda</button></div>
    {view==='agenda' && <nav className="roster-agenda-days" aria-label="Choose agenda day">
      {days.map(day=><button key={day.key} type="button" aria-current={day.key===selectedDate?'date':undefined} className={day.key===today?'roster-agenda-today':undefined} onClick={()=>chooseDate(day.key)}><span>{day.day}</span><small>{day.date}</small>{drafts.some(draft=>draft.date===day.key)&&<small>{drafts.filter(draft=>draft.date===day.key).length} unpublished {drafts.filter(draft=>draft.date===day.key).length===1?'draft':'drafts'}</small>}{day.key===today&&<span className="roster-agenda-today-label">Today</span>}</button>)}
    </nav>}
    {view==='agenda' && <div className="roster-agenda" aria-label={"Shift agenda for "+selectedDate}>{!roster&&<p className="roster-empty" role="status">No fictional scheduled roster is available for this week. Any drafts shown below are unsaved previews, not a complete staff schedule. Actual staffing is unknown.</p>}{days.map((day,i)=>({day,i})).filter(({day})=>day.key===selectedDate).map(({day,i})=><section className="roster-agenda-day" key={day.key} aria-labelledby={'agenda-'+day.key}><h3 id={'agenda-'+day.key}>{day.day} {day.date}{day.key===today?' · Today':''}</h3><ul>{drafts.filter(draft=>draft.date===day.key).map(draft=><li key={draft.id} className="roster-agenda-draft"><strong>{draft.personName}</strong> · {draft.start}–{draft.end}{draft.overnight?" (+1 day)":""}<small> · Unsaved fictional draft — not published</small> <button type="button" aria-label={"Edit unsaved draft for "+draft.personName+" on "+draft.date+" from daily agenda"} onClick={()=>{setEditingDraftId(draft.id);setCopyDraft(null);setDraftOpen(true);setDraftError("");}}>Edit draft</button> <button type="button" aria-label={"Duplicate unsaved draft for "+draft.personName+" on "+draft.date+" from daily agenda"} onClick={()=>{setEditingDraftId(null);setCopyDraft({...draft,id:"copy:"+draft.id});setDraftOpen(true);setDraftError("Change the date or time before adding this duplicate draft.");}}>Duplicate draft</button></li>)}{(roster||[]).filter(person=>person.shifts[i]).map(person=>{const shift=person.shifts[i];const key=rosterShiftKey(person.id,day.key);return <li key={key}><button type="button" className={'roster-agenda-shift '+person.tone} aria-expanded={expandedShift===key} aria-controls={'roster-agenda-detail-'+key} onClick={()=>setExpandedShift(old=>old===key?null:key)}><strong>{person.name}</strong><span>{shift.time}</span><small>{person.role} · Scheduled</small></button><p id={'roster-agenda-detail-'+key} className="roster-shift-detail" hidden={expandedShift!==key}>{expandedShift===key?rosterShiftDescription(person,day,shift):''}</p></li>})}{!(roster||[]).some(person=>person.shifts[i])&&!drafts.some(draft=>draft.date===day.key)&&<li className="roster-off">No fictional shifts available for this day. Actual staffing is unknown</li>}</ul></section>)}</div>}
    {!roster && view==='grid' && drafts.some(draft=>days.some(day=>day.key===draft.date)) && <p className="roster-empty" role="status">Draft-only weekly preview: these are unsaved fictional shifts, not a published roster. Other staffing is unknown; blank cells do not mean staff are off duty.</p>}
    {(roster || drafts.some(draft=>days.some(day=>day.key===draft.date))) && view==='grid' ? <div className="roster-scroll" role="region" aria-label="Weekly shift grid, scroll horizontally if needed" tabIndex={0}>
      <table className="roster-grid">
        <caption className="sr-only">Fictional weekly roster. Shifts show scheduled hours, not actual presence. When no sample roster exists, only unsaved drafts are shown; other staffing is unknown.</caption>
        <thead><tr><th scope="col">Staff</th>{days.map(d=><th scope="col" key={d.key} className={[d.key===today?'roster-today':'',d.key===selectedDate?'roster-selected-day':''].filter(Boolean).join(' ')||undefined} aria-current={d.key===today?'date':undefined}><button type="button" className="roster-day-link" aria-label={`View daily agenda for ${d.day} ${d.date}${d.key===selectedDate?' (selected)':''}${d.key===today?' (today)':''}`} onClick={()=>{chooseDate(d.key);setView("agenda");}}>{d.day}<small>{d.date}</small></button></th>)}</tr></thead>
        <tbody>{(roster || demoRoster(DEMO_WEEK).map(person=>({...person,shifts:Array(7).fill(null)})).filter(person=>drafts.some(draft=>draft.personId===person.id&&days.some(day=>day.key===draft.date)))).map(person=><tr key={person.id}>
          <th scope="row">{person.name}<small>{person.role}</small></th>
          {person.shifts.map((shift,i)=>{const cellDrafts=drafts.filter(draft=>draft.personId===person.id&&draft.date===days[i].key);return <td key={days[i].key} className={[days[i].key===today?'roster-today':'',days[i].key===selectedDate?'roster-selected-day':''].filter(Boolean).join(' ')||undefined>{shift ? <button type="button" className={'roster-shift roster-grid-shift '+person.tone} aria-expanded={expandedShift===rosterShiftKey(person.id,days[i].key)} aria-controls="roster-grid-detail" onClick={()=>setExpandedShift(old=>old===rosterShiftKey(person.id,days[i].key)?null:rosterShiftKey(person.id,days[i].key))}><strong>{shift.time}</strong><small>Scheduled · Details</small></button> : cellDrafts.length===0 ? <span className="roster-off">{roster?'Off':'Unknown'}</span> : null}{cellDrafts.map(draft=><div key={draft.id} className="roster-agenda-draft"><strong>{draft.start}–{draft.end}{draft.overnight?' (+1 day)':''}</strong><small>Unsaved fictional draft · not published</small><button type="button" aria-label={'Edit unsaved draft for '+draft.personName+' on '+draft.date} onClick={()=>{setEditingDraftId(draft.id);setCopyDraft(null);setDraftOpen(true);setDraftError('');}}>Edit draft</button> <button type="button" aria-label={'Duplicate unsaved draft for '+draft.personName+' on '+draft.date+' from weekly grid'} onClick={()=>{setEditingDraftId(null);setCopyDraft({...draft,id:'copy:'+draft.id});setDraftOpen(true);setDraftError('Change the date or time before adding this duplicate draft.');}}>Duplicate draft</button></div>)}</td>})}
        </tr>)}</tbody>
      </table>
      <div id="roster-grid-detail" className="roster-grid-detail" role="status" aria-live="polite">{(()=>{if(!expandedShift)return roster?'Select a scheduled shift to see its details.':'No fictional scheduled shifts available for this week; draft entries are unsaved.';for(const person of roster||[]){for(let i=0;i<days.length;i++){if(person.shifts[i]&&rosterShiftKey(person.id,days[i].key)===expandedShift)return rosterShiftDescription(person,days[i],person.shifts[i]);}}return 'Select a scheduled shift to see its details.';})()}</div>
    </div> : !roster && view==='grid' ? <p className="roster-empty" role="status">No fictional scheduled roster is available for this week. Add a fictional draft to preview it in the weekly grid or switch to Daily agenda. Actual staffing is unknown.</p> : null}
    <div className="roster-footer"><p>Demo only. Creating and publishing shifts requires the authorized Python roster API.</p><button type="button" className="roster-action" disabled>➤ Publish Schedule</button></div>
  </section>;
}
