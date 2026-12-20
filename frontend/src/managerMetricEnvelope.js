/** Validate the manager metric observation envelope v1.
 * Pure client-side contract validation only: this module performs no requests
 * and does not turn a documented contract into an enabled/live API.
 */
export class ManagerMetricEnvelopeError extends Error {
  constructor(message='Invalid manager metric observation v1 envelope') {
    super(message); this.name='ManagerMetricEnvelopeError';
  }
}
const fail=()=>{throw new ManagerMetricEnvelopeError();};
const record=value=>value!==null&&typeof value==='object'&&!Array.isArray(value);
const instantPattern=/^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}(?:\\.\\d+)?(?:Z|[+-]\\d{2}:\\d{2})$/;
function validInstant(value) {
  if(typeof value!=='string'||!instantPattern.test(value))return false;
  const parsed=Date.parse(value);
  if(!Number.isFinite(parsed))return false;
  const date=value.slice(0,10);
  const calendar=new Date(date+'T00:00:00.000Z');
  if(!Number.isFinite(calendar.getTime())||calendar.toISOString().slice(0,10)!==date)return false;
  const time=value.slice(11,19).split(':').map(Number);
  if(time[0]>23||time[1]>59||time[2]>59)return false;
  const zone=value.endsWith('Z')?null:value.slice(-6);
  if(zone&&(Number(zone.slice(1,3))>23||Number(zone.slice(4,6))>59))return false;
  return true;
}
function validValue(value) {
  if(value===null)return false;
  if(typeof value==='number')return Number.isFinite(value);
  if(['string','boolean'].includes(typeof value))return true;
  if(Array.isArray(value))return value.every(item=>item===null||typeof item==='string'||typeof item==='boolean'||(typeof item==='number'&&Number.isFinite(item)));
  if(record(value))return Object.values(value).every(item=>item===null||typeof item==='string'||typeof item==='boolean'||(typeof item==='number'&&Number.isFinite(item)));
  return false;
}
function validTimezone(value) {
  if(typeof value!=='string'||!value.trim())return false;
  try { new Intl.DateTimeFormat('en',{timeZone:value}); return true; }
  catch(error) { if(error instanceof RangeError)return false; throw error; }
}
/** Parse one observation. Preserve state distinctions; never coerce null to zero. */
export function parseManagerMetricEnvelope(payload) {
  if(!record(payload)||typeof payload.metric_key!=='string'||!payload.metric_key.trim()||
     !['available','empty','unavailable','stale','forbidden'].includes(payload.state)||
     typeof payload.unit!=='string'||!payload.unit.trim()||
     !validInstant(payload.observed_at)||!validInstant(payload.generated_at)||
     !(payload.source_as_of===null||validInstant(payload.source_as_of))||
     !validTimezone(payload.venue_timezone)||
     !(payload.reason_code===null||(typeof payload.reason_code==='string'&&payload.reason_code.trim()))||
     typeof payload.provenance!=='string'||!payload.provenance.trim())fail();
  const {state,value,source_as_of:sourceAsOf,reason_code:reasonCode}=payload;
  if(state==='available'&&(!validValue(value)||sourceAsOf===null))fail();
  if(state==='empty'&&!(value===0||(Array.isArray(value)&&value.length===0)||record(value)&&Object.keys(value).length===0))fail();
  if((state==='unavailable'||state==='forbidden')&&value!==null)fail();
  if(state==='stale'&&value!==null&&!validValue(value))fail();
  if(['unavailable','stale','forbidden'].includes(state)&&!reasonCode)fail();
  if(state==='forbidden'&&value!==null)fail();
  return Object.freeze({
    metricKey:payload.metric_key,state,value,unit:payload.unit,
    sourceAsOf,observedAt:payload.observed_at,generatedAt:payload.generated_at,
    venueTimezone:payload.venue_timezone,reasonCode,provenance:payload.provenance
  });
}
