import test from 'node:test';
import assert from 'node:assert/strict';
import {parseOperationalMetrics,OperationalMetricsContractError,OPERATIONAL_KPIS} from '../src/operationalMetricsContract.js';
const valid=()=>({version:'1',venue:{id:'venue-a'},range:'week',timezone:'Europe/Brussels',generated_at:'2026-12-25T12:00:00Z',kpis:Object.fromEntries(OPERATIONAL_KPIS.map(name=>[name,{value:name==='captured_sales_cents'?12345:0,status:'available',source:'synthetic',as_of:'2026-12-25T11:59:00Z'}]))});
const parse=p=>parseOperationalMetrics(p,{expectedVenueId:'venue-a',range:'week'});
test('parses the private Python WSGI v1 envelope and preserves integer cents',()=>{const result=parse(valid());assert.equal(result.kpis.captured_sales_cents.value,12345);assert.equal(result.kpis.pending_requests.value,0);assert.ok(Object.isFrozen(result.kpis));});
test('keeps unavailable metrics null rather than converting them to zero',()=>{const p=valid();p.kpis.open_kitchen_tickets={value:null,status:'unavailable',source:'kds',as_of:null};assert.equal(parse(p).kpis.open_kitchen_tickets.value,null);});
test('preserves Python stale observations and their original source timestamp',()=>{const p=valid();p.kpis.accepted_orders={value:7,status:'stale',source:'orders-projection',as_of:'2026-12-25T10:00:00Z'};const metric=parse(p).kpis.accepted_orders;assert.equal(metric.status,'stale');assert.equal(metric.value,7);assert.equal(metric.asOf,'2026-12-25T10:00:00Z');});
test('rejects stale observations without a value, source or source timestamp',()=>{for(const patch of [{value:null},{source:null},{as_of:null}]){const p=valid();p.kpis.accepted_orders={value:7,status:'stale',source:'orders-projection',as_of:'2026-12-25T10:00:00Z',...patch};assert.throws(()=>parse(p),OperationalMetricsContractError);}});
test('rejects missing trusted venue, cross-venue payload and mismatched range/version',()=>{assert.throws(()=>parseOperationalMetrics(valid(),{range:'week'}),OperationalMetricsContractError);for(const patch of [{venue:{id:'venue-b'}},{range:'day'},{version:2}])assert.throws(()=>parse({...valid(),...patch}),OperationalMetricsContractError);});
test('rejects missing, extra and malformed KPI entries',()=>{const p=valid();delete p.kpis.accepted_orders;assert.throws(()=>parse(p),OperationalMetricsContractError);const q=valid();q.kpis.extra={};assert.throws(()=>parse(q),OperationalMetricsContractError);const r=valid();r.kpis.occupied_tables.value=-1;assert.throws(()=>parse(r),OperationalMetricsContractError);});
test('rejects numeric values for unavailable and missing values for available metrics',()=>{const p=valid();p.kpis.actual_clocked_in_staff={value:0,status:'unavailable',source:null,as_of:null};assert.throws(()=>parse(p),OperationalMetricsContractError);const q=valid();q.kpis.scheduled_staff.value=null;assert.throws(()=>parse(q),OperationalMetricsContractError);});
test('rejects invalid timezone, timestamps and non-integer cents',()=>{for(const patch of [{timezone:'Europe/Imaginary'},{generated_at:'today'}])assert.throws(()=>parse({...valid(),...patch}),OperationalMetricsContractError);const p=valid();p.kpis.captured_sales_cents.value=12.5;assert.throws(()=>parse(p),OperationalMetricsContractError);});
test('rejects impossible calendar dates and out-of-range clock or offset fields',()=>{
  for(const timestamp of ['2026-02-30T12:00:00Z','2026-13-01T12:00:00Z','2026-12-01T24:00:00Z','2026-12-01T12:60:00Z','2026-12-01T12:00:60Z','2026-12-01T12:00:00+24:00','2026-12-01T12:00:00+01:60']){
    const payload=valid();payload.generated_at=timestamp;
    assert.throws(()=>parse(payload),OperationalMetricsContractError,timestamp);
  }
  const payload=valid();payload.kpis.scheduled_staff.as_of='2026-02-29T09:00:00Z';
  assert.throws(()=>parse(payload),OperationalMetricsContractError);
});
