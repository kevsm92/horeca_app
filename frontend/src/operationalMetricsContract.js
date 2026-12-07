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
const instant=v=>typeof v==='string'&&/^\\d{4}-\\d\\d-\\d\\dT\\d\\d:\\d\\d:\\d\\d(?:\\.\\d+)?(?:Z|[+-]\\d\\d:\\d\\d)$/.test(v)&&Number.isFinite(Date.parse(v));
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
  const keys=Object.keys(payload.kpis);
  if(keys.length!==OPERATIONAL_KPIS.length||OPERATIONAL_KPIS.some(key=>!Object.hasOwn(payload.kpis,key)))fail();
  const kpis={};
  for(const name of OPERATIONAL_KPIS){
    const metric=payload.kpis[name];
    if(!record(metric)||!['available','unavailable'].includes(metric.status)||
       !(metric.source===null||(typeof metric.source==='string'&&metric.source.trim()))||
       !(metric.as_of===null||instant(metric.as_of)))fail();
    if(metric.status==='available'){
      if(!Number.isSafeInteger(metric.value)||metric.value<0||typeof metric.source!=='string')fail();
    }else if(metric.value!==null)fail();
    kpis[name]=Object.freeze({value:metric.value,status:metric.status,source:metric.source,asOf:metric.as_of});
  }
  return Object.freeze({version:1,venueId:payload.venue.id,range:payload.range,
    timezone:payload.timezone,generatedAt:payload.generated_at,kpis:Object.freeze(kpis)});
}
