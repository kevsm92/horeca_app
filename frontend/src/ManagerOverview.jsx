import React,{useRef,useState} from 'react';
import {historicalRangeLabel,historicalEmptyMessage,HISTORICAL_RANGES} from './historicalMetrics.js';
import {safeDemoDashboardMetrics} from './dashboardMetrics.js';
import {FICTIONAL_WEEKLY_ORDERS,fictionalOrderBarPercent,nextExampleDaySelection,fictionalOrderDayComparison,exampleDayForArrowKey} from './fictionalOrderPattern.js';
import {historicalViewMessage,historicalViewAccessibility,historicalConnectionNotice} from './historicalViewState.js';
import './managerOverview.css';
export default function ManagerOverview({tables,orders,orderValueCents,onTables,onOrders,onStaff,historicalState='unavailable'}) {
  const [range,setRange]=useState('week');
  const [selectedExampleDay,setSelectedExampleDay]=useState(null);
  const dayButtonRefs=useRef({});
  const selectedComparison=fictionalOrderDayComparison(selectedExampleDay);
  const historicalStatus=historicalViewMessage(historicalState);
  const historicalA11y=historicalViewAccessibility(historicalState);
  const {metrics,invalidDemoData}=safeDemoDashboardMetrics({tables,orders,orderValueCents});
  return <section aria-labelledby="manager-overview-title" className="manager-overview">
    <div className="manager-overview-heading"><div><h2 id="manager-overview-title">Manager overview</h2><p>Fictional venue preview. Live workforce and financial totals are not connected.</p></div><span className="manager-overview-mode">DEMO · NOT LIVE</span></div>
    {invalidDemoData && <p role="alert">Fictional dashboard counts are unavailable because the demo data is invalid. No operational totals have been inferred.</p>}
    <div className="manager-overview-kpi-groups">
      {[{source:'demo',title:'Fictional venue snapshot',description:'Browser-only example counts. Not verified operational records.'},{source:'unavailable',title:'Live operational metrics',description:'Unavailable until an authorized, venue-scoped Python API provides verified data.'}].map(group=>{
        const groupMetrics=metrics.filter(metric=>metric.source===group.source);
        return <section key={group.source} className="manager-overview-kpi-group" aria-labelledby={'manager-kpi-'+group.source}>
          <div className="manager-overview-kpi-heading"><h3 id={'manager-kpi-'+group.source}>{group.title}</h3><p>{group.description}</p></div>
          {groupMetrics.length>0 ? <div className="manager-overview-metrics">{groupMetrics.map(metric=><article key={metric.id} className="manager-overview-metric"><span>{metric.label}</span><strong>{metric.value}</strong><small>{metric.status}</small><p>{metric.detail}</p></article>)}</div> : <p className="manager-overview-kpi-empty">Fictional counts unavailable; no values inferred from invalid demo data.</p>}
        </section>;
      })}
    </div>
    <div className="manager-overview-actions"><button type="button" onClick={onTables}>Open floor plan</button><button type="button" onClick={onOrders}>Take order</button><button type="button" onClick={onStaff}>Open weekly staff roster</button></div>
    <section className="manager-illustration" aria-labelledby="manager-illustration-title">
      <div><h3 id="manager-illustration-title">Illustrative weekly order pattern</h3><p>Fixed fictional example · not venue records, a forecast, captured revenue, or live statistics.</p></div>
      <ol className="manager-illustration-bars" aria-label="Fictional example orders by weekday; select a day to inspect its example count">
        {FICTIONAL_WEEKLY_ORDERS.map(({day,count})=><li key={day} aria-label={day+': '+count+' fictional example orders'}><button type="button" className="manager-illustration-day" ref={node=>{dayButtonRefs.current[day]=node;}} onKeyDown={event=>{if(event.key==='Escape'){event.preventDefault();setSelectedExampleDay(null);return;}const target=exampleDayForArrowKey(day,event.key);if(target!==null){event.preventDefault();setSelectedExampleDay(target);dayButtonRefs.current[target]?.focus();}}} aria-keyshortcuts="ArrowLeft ArrowRight Home End Escape" aria-pressed={selectedExampleDay===day} aria-label={`${day}: ${count} fictional example orders. ${selectedExampleDay===day?'Selected':'Select day'}.`} onClick={()=>setSelectedExampleDay(previous=>nextExampleDaySelection(previous,day))}><span className="manager-illustration-bar" style={{height:fictionalOrderBarPercent(count)+'%'}} aria-hidden="true"/><strong>{count}</strong><small>{day}</small></button></li>)}
      </ol>
      <p className="manager-illustration-selection" role="status" aria-live="polite">{selectedExampleDay===null?'Select a weekday bar for its fictional example count. Use Left/Right arrows or Home/End to move between days; press Escape or select the same day again to clear.':`${selectedExampleDay}: ${selectedComparison.count} fictional example orders, ${Math.abs(selectedComparison.difference).toFixed(1)} ${selectedComparison.difference>=0?'above':'below'} the fictional daily average of ${selectedComparison.weeklyAverage.toFixed(1)}. Not actual venue activity.`}</p>
      <p className="manager-illustration-disclaimer">Fictional seven-day example total: {fictionalOrderDayComparison('Mon').weeklyTotal} orders. Comparisons use this fixed illustration only, not real venue activity.</p>
      <details className="manager-illustration-data">
        <summary>View fictional order counts as a table</summary>
        <table>
          <caption>Illustrative fictional order counts by weekday — not venue data</caption>
          <thead><tr><th scope="col">Weekday</th><th scope="col">Example orders</th></tr></thead>
          <tbody>{FICTIONAL_WEEKLY_ORDERS.map(({day,count})=><tr key={day} aria-selected={selectedExampleDay===day}><th scope="row">{day}{selectedExampleDay===day?' (selected)':''}</th><td><button type="button" aria-pressed={selectedExampleDay===day} aria-label={`${selectedExampleDay===day?"Clear selection for":"Select"} ${day}, ${count} fictional example orders`} onClick={()=>setSelectedExampleDay(previous=>nextExampleDaySelection(previous,day))}>{count} · {selectedExampleDay===day?"Clear selection":"Select day"}</button></td></tr>)}</tbody>
        </table>
      </details>
      <p className="manager-illustration-disclaimer">Illustration only. Historical operational trends below remain unavailable until the authorized Python API supplies verified records.</p>
    </section>
    <section className="manager-history" aria-labelledby="manager-history-title">
      <div className="manager-history-heading"><div><h3 id="manager-history-title">Operational trends</h3><p>{historicalConnectionNotice(historicalState)}</p></div>
        <label htmlFor="manager-history-range">Time range <select id="manager-history-range" value={range} onChange={event=>setRange(event.target.value)}>{HISTORICAL_RANGES.map(item=><option key={item.id} value={item.id}>{item.label}</option>)}</select></label>
      </div>
      <dl className="manager-history-freshness" aria-label="Operational trend data status">
        <div><dt>Source</dt><dd>Authenticated Python API</dd></div>
        <div><dt>Venue scope</dt><dd>Server-derived · not verified</dd></div>
        <div><dt>Last refreshed</dt><dd>Never · live feed unavailable</dd></div>
      </dl>
      <div className="manager-history-empty" role={historicalA11y.role} aria-live={historicalA11y.live} aria-busy={historicalA11y.busy}><strong>{historicalStatus.title}</strong><p>{historicalState==='unavailable'?historicalEmptyMessage(range):historicalStatus.detail}</p></div>
      <section className="manager-history-chart" aria-labelledby="manager-history-chart-title">
        <div className="manager-history-chart-heading">
          <div>
            <h4 id="manager-history-chart-title">Time-series view</h4>
            <p>Chart shell reserved for verified Python observations. No synthetic line is drawn.</p>
          </div>
          <span className="manager-history-chart-status">UNAVAILABLE</span>
        </div>
        <div className="manager-history-chart-frame" role="img" aria-label={`Historical operational time-series chart for the ${historicalRangeLabel(range)} period. Data unavailable until the authorized Python API provides verified observations.`}>
          <div className="manager-history-chart-y-axis" aria-hidden="true"><span>Higher</span><span>Typical</span><span>Lower</span></div>
          <div className="manager-history-chart-plot" aria-hidden="true">
            <span className="manager-history-gridline manager-history-gridline-top"></span>
            <span className="manager-history-gridline manager-history-gridline-middle"></span>
            <span className="manager-history-gridline manager-history-gridline-bottom"></span>
            <span className="manager-history-chart-empty-mark">No verified observations</span>
          </div>
        </div>
        <p className="manager-history-chart-note">The selected range changes the requested period label only. Until the Python API returns authenticated, venue-scoped observations, the chart remains empty rather than estimating values from demo orders, scheduled shifts or table occupancy.</p>
      </section>
      <table className="manager-history-table"><caption>Historical operational metrics · {historicalRangeLabel(range)} · {historicalStatus.title}</caption><thead><tr><th scope="col">Metric</th><th scope="col">Selected period</th><th scope="col">Status</th></tr></thead><tbody>{['Orders','Captured revenue','Occupied tables','Actual staff attendance'].map(name=><tr key={name}><th scope="row">{name}</th><td>{historicalRangeLabel(range)}</td><td>{historicalStatus.title}</td></tr>)}</tbody></table>
    </section>
    <p className="manager-overview-note">Scheduled shifts never establish actual presence. Demo order value does not represent captured revenue. No historical chart is shown without verified historical records.</p>
  </section>;
}
