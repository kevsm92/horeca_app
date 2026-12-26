import test from 'node:test';
import assert from 'node:assert/strict';
import {parseManagerMetricEnvelope,ManagerMetricEnvelopeError} from '../src/managerMetricEnvelope.js';

const base={
  metric_key:'attendance.clocked_in.v1',state:'available',value:0,unit:'people',
  source_as_of:'2026-12-20T13:00:00Z',observed_at:'2026-12-20T13:00:02Z',
  generated_at:'2026-12-20T13:00:03Z',venue_timezone:'Europe/Brussels',
  reason_code:null,provenance:'attendance-projection.v1'
};
const parse=overrides=>parseManagerMetricEnvelope({...base,...overrides});

test('preserves verified zero as available and keeps source time distinct from generation time',()=>{
  const metric=parse();
  assert.equal(metric.state,'available');
  assert.equal(metric.value,0);
  assert.equal(metric.sourceAsOf,base.source_as_of);
  assert.equal(metric.generatedAt,base.generated_at);
});
test('preserves empty as distinct from unavailable',()=>{
  assert.equal(parse({state:'empty',value:0,source_as_of:null}).state,'empty');
  assert.equal(parse({state:'empty',value:[] ,source_as_of:null}).state,'empty');
  assert.throws(()=>parse({state:'empty',value:null}),ManagerMetricEnvelopeError);
});
test('unavailable and forbidden cannot leak plausible values',()=>{
  for(const state of ['unavailable','forbidden']){
    assert.equal(parse({state,value:null,source_as_of:null,reason_code:'adapter_not_configured'}).value,null);
    assert.throws(()=>parse({state,value:0,reason_code:'permission_denied'}),ManagerMetricEnvelopeError);
  }
});
test('stale is retained as stale with its original source timestamp',()=>{
  const metric=parse({state:'stale',value:12,reason_code:'freshness_limit_exceeded'});
  assert.equal(metric.state,'stale');
  assert.equal(metric.value,12);
  assert.equal(metric.sourceAsOf,base.source_as_of);
});
test('available values require a source timestamp and non-null typed value',()=>{
  assert.throws(()=>parse({source_as_of:null}),ManagerMetricEnvelopeError);
  assert.throws(()=>parse({value:null}),ManagerMetricEnvelopeError);
  assert.throws(()=>parse({value:Infinity}),ManagerMetricEnvelopeError);
});
test('rejects malformed timestamps, timezone, state and provenance',()=>{
  for(const overrides of [
    {observed_at:'2026-02-30T12:00:00Z'},
    {generated_at:'2026-12-20T12:61:00Z'},
    {source_as_of:'2026-12-20T12:00:00'},
    {venue_timezone:'Mars/Olympus'},
    {state:'unknown'},
    {provenance:''}
  ]) assert.throws(()=>parse(overrides),ManagerMetricEnvelopeError);
});
test('non-available states require an explanatory reason code where specified',()=>{
  for(const state of ['unavailable','stale','forbidden'])
    assert.throws(()=>parse({state,value:state==='stale'?4:null,reason_code:null}),ManagerMetricEnvelopeError);
});
