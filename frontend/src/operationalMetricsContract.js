/** Parser for the private Python WSGI operational-metrics v1 response.
 * This validates payloads only. It does not activate networking or imply that
 * the injected WSGI adapter is hosted behind verified session/CSRF controls.
 */
export const OPERATIONAL_KPIS = Object.freeze([
  'actual_clocked_in_staff', 'scheduled_staff', 'upcoming_shifts',
  'pending_requests', 'accepted_orders', 'open_kitchen_tickets',
  'occupied_tables', 'captured_sales_cents'
]);
export class OperationalMetricsContractError extends Error {
  constructor() { super('Invalid Python operational-metrics response.'); this.name='OperationalMetricsContractError'; }
}
const fail=()=>{throw new OperationalMetricsContractError();};
const record=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
// Date.parse alone normalizes some impossible dates (for example February 30).
// Validate calendar and clock components before accepting an ISO-8601 instant.
const INSTANT_PATTERN=/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.\d+)?(Z|([+-])(\d{2}):(\d{2}))$/;
const instant=v=>{
  if(typeof v!=='string')return false;
  const match=INSTANT_PATTERN.exec(v);
  if(!match)return false;
  const [,year,month,day,hour,minute,second,zone,,offsetHour,offsetMinute]=match;
  // Python datetime (the WSGI source type) has no year zero; reject it rather
  // than accepting a timestamp the authoritative backend cannot emit.
  if(Number(year)===0)return false;
  const datePart=year+'-'+month+'-'+day;
  const calendarDate=new Date(datePart+'T00:00:00.000Z');
  if(!Number.isFinite(calendarDate.getTime())||calendarDate.toISOString().slice(0,10)!==datePart)return false;
  if(Number(hour)>23||Number(minute)>59||Number(second)>59)return false;
  if(zone!=='Z'&&(Number(offsetHour)>23||Number(offsetMinute)>59))return false;
  return Number.isFinite(Date.parse(v));
};
function validTimezone(value){
  if(typeof value!=='string'||!value.trim())return false;
  try { new Intl.DateTimeFormat('en',{timeZone:value}); return true; }
  catch(error){ if(error instanceof RangeError)return false; throw error; }
}
/** expectedVenueId must come from trusted authenticated application context. */
export function parseOperationalMetrics(payload,{expectedVenueId,range}={}){
  if(!record(payload)||payload.version!=='1'||!record(payload.venue)||
     typeof expectedVenueId!=='string'||!expectedVenueId.trim()||
     payload.venue.id!==expectedVenueId||!['day','week','month'].includes(range)||
     payload.range!==range||!instant(payload.generated_at)||
     !validTimezone(payload.timezone)||!record(payload.kpis))fail();
  const generatedAtMs=Date.parse(payload.generated_at);
  const keys=Object.keys(payload.kpis);
  if(keys.length!==OPERATIONAL_KPIS.length||OPERATIONAL_KPIS.some(key=>!Object.hasOwn(payload.kpis,key)))fail();
  const kpis={};
  for(const name of OPERATIONAL_KPIS){
    const metric=payload.kpis[name];
    if(!record(metric)||!['available','unavailable','stale','mock'].includes(metric.status)||
       !(metric.source===null||(typeof metric.source==='string'&&metric.source.trim()))||
       !(metric.as_of===null||instant(metric.as_of)))fail();
    // Python operational_stats rejects source_as_of later than generated_at.
    // Enforce the same invariant here so future observations cannot be
    // presented as valid freshness or historical provenance.
    if(metric.as_of!==null&&Date.parse(metric.as_of)>generatedAtMs)fail();
    if(metric.status==='available'){
      if(!Number.isSafeInteger(metric.value)||metric.value<0||typeof metric.source!=='string'||metric.source==='synthetic')fail();
    }else if(metric.status==='unavailable'){
      // The Python domain's unavailable() projection always has no source timestamp.
      // A timestamp here would falsely imply that an unavailable value was observed.
      if(metric.value!==null||metric.as_of!==null)fail();
    }else if(metric.status==='mock'){
      // Python marks synthetic fixtures as mock; never normalize them to live.
      if(!Number.isSafeInteger(metric.value)||metric.value<0||metric.source!=='synthetic')fail();
    }else if(metric.status==='stale'){
      // Python may downgrade an old but otherwise valid observation to stale.
      // Keep its value and original source timestamp; never relabel it current.
      if(!Number.isSafeInteger(metric.value)||metric.value<0||
         typeof metric.source!=='string'||!metric.source.trim()||metric.as_of===null)fail();
    }else if(metric.value!==null)fail();
    kpis[name]=Object.freeze({value:metric.value,status:metric.status,source:metric.source,asOf:metric.as_of});
  }
  return Object.freeze({version:1,venueId:payload.venue.id,range:payload.range,
    timezone:payload.timezone,generatedAt:payload.generated_at,kpis:Object.freeze(kpis)});
}
