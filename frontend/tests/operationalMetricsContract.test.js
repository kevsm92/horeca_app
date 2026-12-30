import test from 'node:test';
import assert from 'node:assert/strict';
import {parseOperationalMetrics,OperationalMetricsContractError,OPERATIONAL_KPIS} from '../src/operationalMetricsContract.js';
const valid=()=>({version:'1',venue:{id:'venue-a'},range:'week',timezone:'Europe/Brussels',generated_at:'2026-12-25T12:00:00Z',kpis:Object.fromEntries(OPERATIONAL_KPIS.map(name=>[name,{value:name==='captured_sales_cents'?12345:0,status:'available',source:'fixture-read-model',as_of:'2026-12-25T11:59:00Z'}]))});
const parse=p=>parseOperationalMetrics(p,{expectedVenueId:'venue-a',range:'week'});
test('parses the private Python WSGI v1 envelope and preserves integer cents',()=>{const result=parse(valid());assert.equal(result.kpis.captured_sales_cents.value,12345);assert.equal(result.kpis.pending_requests.value,0);assert.ok(Object.isFrozen(result.kpis));});
test('preserves Python synthetic mock metrics without promoting them to available',()=>{const p=valid();p.kpis.scheduled_staff={value:3,status:'mock',source:'synthetic',as_of:null};const metric=parse(p).kpis.scheduled_staff;assert.equal(metric.status,'mock');assert.equal(metric.value,3);assert.equal(metric.source,'synthetic');assert.equal(metric.asOf,null);});
test('rejects mock metrics without synthetic provenance and available metrics marked synthetic',()=>{const p=valid();p.kpis.scheduled_staff={value:3,status:'mock',source:'fixture-read-model',as_of:null};assert.throws(()=>parse(p),OperationalMetricsContractError);const q=valid();q.kpis.scheduled_staff={value:3,status:'available',source:'synthetic',as_of:null};assert.throws(()=>parse(q),OperationalMetricsContractError);});
test('keeps unavailable metrics null rather than converting them to zero',()=>{const p=valid();p.kpis.open_kitchen_tickets={value:null,status:'unavailable',source:'kds',as_of:null};assert.equal(parse(p).kpis.open_kitchen_tickets.value,null);});
test('preserves Python stale observations and their original source timestamp',()=>{const p=valid();p.kpis.accepted_orders={value:7,status:'stale',source:'orders-projection',as_of:'2026-12-25T10:00:00Z'};const metric=parse(p).kpis.accepted_orders;assert.equal(metric.status,'stale');assert.equal(metric.value,7);assert.equal(metric.asOf,'2026-12-25T10:00:00Z');});
test('rejects stale observations without a value, source or source timestamp',()=>{for(const patch of [{value:null},{source:null},{as_of:null}]){const p=valid();p.kpis.accepted_orders={value:7,status:'stale',source:'orders-projection',as_of:'2026-12-25T10:00:00Z',...patch};assert.throws(()=>parse(p),OperationalMetricsContractError);}});
test('rejects missing trusted venue, cross-venue payload and mismatched range/version',()=>{assert.throws(()=>parseOperationalMetrics(valid(),{range:'week'}),OperationalMetricsContractError);for(const patch of [{venue:{id:'venue-b'}},{range:'day'},{version:2}])assert.throws(()=>parse({...valid(),...patch}),OperationalMetricsContractError);});
test('rejects missing, extra and malformed KPI entries',()=>{const p=valid();delete p.kpis.accepted_orders;assert.throws(()=>parse(p),OperationalMetricsContractError);const q=valid();q.kpis.extra={};assert.throws(()=>parse(q),OperationalMetricsContractError);const r=valid();r.kpis.occupied_tables.value=-1;assert.throws(()=>parse(r),OperationalMetricsContractError);});
test('rejects an unavailable KPI carrying a source timestamp',()=>{const p=valid();p.kpis.actual_clocked_in_staff={value:null,status:'unavailable',source:'attendance',as_of:'2026-12-25T11:59:00Z'};assert.throws(()=>parse(p),OperationalMetricsContractError);});
test('rejects numeric values for unavailable and missing values for available metrics',()=>{const p=valid();p.kpis.actual_clocked_in_staff={value:0,status:'unavailable',source:null,as_of:null};assert.throws(()=>parse(p),OperationalMetricsContractError);const q=valid();q.kpis.scheduled_staff.value=null;assert.throws(()=>parse(q),OperationalMetricsContractError);});
test('rejects invalid timezone, timestamps and non-integer cents',()=>{for(const patch of [{timezone:'Europe/Imaginary'},{generated_at:'today'}])assert.throws(()=>parse({...valid(),...patch}),OperationalMetricsContractError);const p=valid();p.kpis.captured_sales_cents.value=12.5;assert.throws(()=>parse(p),OperationalMetricsContractError);});
test('rejects impossible calendar dates and out-of-range clock or offset fields',()=>{
  for(const timestamp of ['0000-01-01T00:00:00Z','2026-02-30T12:00:00Z','2026-13-01T12:00:00Z','2026-12-01T24:00:00Z','2026-12-01T12:60:00Z','2026-12-01T12:00:60Z','2026-12-01T12:00:00+24:00','2026-12-01T12:00:00+01:60']){
    const payload=valid();payload.generated_at=timestamp;
    assert.throws(()=>parse(payload),OperationalMetricsContractError,timestamp);
  }
  const payload=valid();payload.kpis.scheduled_staff.as_of='2026-02-29T09:00:00Z';
  assert.throws(()=>parse(payload),OperationalMetricsContractError);
});

import {HISTORICAL_VIEW_STATES,historicalViewMessage,historicalViewAccessibility,historicalConnectionNotice} from '../src/historicalViewState.js';

test('all manager historical states have explicit immutable messages',()=>{
  assert.deepEqual(HISTORICAL_VIEW_STATES,['unavailable','loading','empty','error','stale','forbidden']);
  for(const state of HISTORICAL_VIEW_STATES){const message=historicalViewMessage(state);assert.equal(message.state,state);assert.ok(message.title.length>0&&message.detail.length>0);assert.equal(Object.isFrozen(message),true);}
});
test('only loading historical state is announced as busy',()=>{
  for(const state of HISTORICAL_VIEW_STATES)assert.equal(historicalViewAccessibility(state).busy,state==='loading');
});
test('error and forbidden historical states use assertive alert semantics',()=>{
  for(const state of ['error','forbidden'])assert.deepEqual(historicalViewAccessibility(state),{role:'alert',busy:false,live:'assertive'});
});
test('other historical states use polite status semantics',()=>{
  for(const state of ['unavailable','loading','empty','stale'])assert.deepEqual(historicalViewAccessibility(state),{role:'status',busy:state==='loading',live:'polite'});
});
test('retry is offered only for recoverable historical error and stale states',()=>{
  for(const state of HISTORICAL_VIEW_STATES)assert.equal(historicalViewMessage(state).retry,['error','stale'].includes(state));
});
test('historical presentation states never imply that an authenticated request occurred',()=>{
  assert.match(historicalConnectionNotice('unavailable'),/not connected/);
  for(const state of HISTORICAL_VIEW_STATES.filter(value=>value!=='unavailable'))assert.match(historicalConnectionNotice(state),/No authenticated Python API request was made/);
});
test('unknown historical states fail closed',()=>{
  for(const helper of [historicalViewMessage,historicalViewAccessibility,historicalConnectionNotice]){assert.throws(()=>helper('ready'),TypeError);assert.throws(()=>helper(null),TypeError);}
});
test('rejects KPI source timestamps later than the Python response generation time',()=>{
  for(const status of ['available','stale','mock']){
    const payload=valid();
    payload.kpis.accepted_orders={value:7,status,source:status==='mock'?'synthetic':'orders-projection',as_of:'2026-12-25T12:00:01Z'};
    assert.throws(()=>parse(payload),OperationalMetricsContractError,status+' source timestamp is in the future');
  }
});
test('accepts a KPI source timestamp equal to the Python response generation time',()=>{
  const payload=valid();
  payload.kpis.accepted_orders.as_of=payload.generated_at;
  assert.equal(parse(payload).kpis.accepted_orders.asOf,payload.generated_at);
});
