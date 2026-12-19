// Static, synthetic illustration only. Never substitute for authenticated venue metrics.
export const FICTIONAL_WEEKLY_ORDERS = Object.freeze([
  Object.freeze({day:'Mon',count:8}),
  Object.freeze({day:'Tue',count:12}),
  Object.freeze({day:'Wed',count:10}),
  Object.freeze({day:'Thu',count:16}),
  Object.freeze({day:'Fri',count:24}),
  Object.freeze({day:'Sat',count:28}),
  Object.freeze({day:'Sun',count:18}),
]);
export function fictionalOrderBarPercent(count) {
  if (!Number.isFinite(count) || count < 0) return 0;
  const max = Math.max(...FICTIONAL_WEEKLY_ORDERS.map(item => item.count));
  return Math.min(100, count / max * 100);
}

// Pure UI selection state for the fictional illustration; no venue data is read.
export function nextExampleDaySelection(previous, day) {
  if (!FICTIONAL_WEEKLY_ORDERS.some(item=>item.day===day)) return previous;
  return previous===day ? null : day;
}

// Comparison is strictly within the fixed fictional illustration, never real KPI data.
export function fictionalOrderDayComparison(day) {
  const selected = FICTIONAL_WEEKLY_ORDERS.find(item=>item.day===day);
  if (!selected) return null;
  const total = FICTIONAL_WEEKLY_ORDERS.reduce((sum,item)=>sum+item.count,0);
  const average = total/FICTIONAL_WEEKLY_ORDERS.length;
  const difference = selected.count-average;
  return {count:selected.count,weeklyTotal:total,weeklyAverage:average,difference};
}

/** Keyboard navigation for the fictional weekday chart; no operational data involved.
 * Returns null for keys that should retain native button behavior.
 */
export function exampleDayForArrowKey(day,key) {
  const index=FICTIONAL_WEEKLY_ORDERS.findIndex(item=>item.day===day);
  if(index<0)return null;
  if(key==='Home')return FICTIONAL_WEEKLY_ORDERS[0].day;
  if(key==='End')return FICTIONAL_WEEKLY_ORDERS[FICTIONAL_WEEKLY_ORDERS.length-1].day;
  if(key==='ArrowRight')return FICTIONAL_WEEKLY_ORDERS[(index+1)%FICTIONAL_WEEKLY_ORDERS.length].day;
  if(key==='ArrowLeft')return FICTIONAL_WEEKLY_ORDERS[(index+FICTIONAL_WEEKLY_ORDERS.length-1)%FICTIONAL_WEEKLY_ORDERS.length].day;
  return null;
}
