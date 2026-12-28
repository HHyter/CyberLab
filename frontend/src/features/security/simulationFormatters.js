const UNKNOWN_VALUE = 'Unknown';

/**
 * Build a manual result from an operator's explicit observation. This helper
 * never supplies latency; latency is calculated only by the confirmed-alert path.
 * @param {boolean|null} detected
 * @param {string} notes
 * @returns {{result:{evidence_source:'manual',detected:boolean,notes:string}}|null}
 */
export function buildManualSimulationResult(detected, notes) {
  const normalizedNotes = notes.trim();
  if (detected !== true && detected !== false) return null;
  if (!normalizedNotes) return null;
  return { result: { evidence_source: 'manual', detected, notes: normalizedNotes } };
}

/**
 * Format an API timestamp in UTC so display never depends on the browser's locale timezone.
 * @param {string|null|undefined} value
 */
export function formatSimulationTimestamp(value) {
  if (!value) return UNKNOWN_VALUE;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return UNKNOWN_VALUE;
  const formatted = new Intl.DateTimeFormat('en-GB', {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
    timeZone: 'UTC',
  }).format(date);
  return `${formatted} UTC`;
}

/** @typedef {{alert_id:number,rule_id:string,severity:string,event_at:string|null,notification_at:string|null,match_method:string,match_reason:string,linked_at:string}} SimulationTimelineAlert */
/** @typedef {{id:number,scenario_title:string,status:string,created_at:string,started_at:string|null,ended_at:string|null,alerts:SimulationTimelineAlert[]}} SimulationTimelineInput */
/** @typedef {{key:string,timestamp:string,label:string,detail:string,order:number,sortValue:number}} SimulationTimelineEvent */

/**
 * Build a chronological view from persisted session, alert, notification and link timestamps.
 * Missing source times are kept out of the timeline and remain Unknown in the detail fields.
 * @param {SimulationTimelineInput} simulation
 * @returns {SimulationTimelineEvent[]}
 */
export function buildSimulationTimeline(simulation) {
  /** @type {SimulationTimelineEvent[]} */
  const events = [];
  let order = 0;
  /** @param {string} key @param {string|null|undefined} timestamp @param {string} label @param {string} detail */
  const add = (key, timestamp, label, detail) => {
    if (!timestamp) return;
    const parsed = Date.parse(timestamp);
    events.push({
      key,
      timestamp,
      label,
      detail,
      order: order++,
      sortValue: Number.isNaN(parsed) ? Number.POSITIVE_INFINITY : parsed,
    });
  };

  add('planned', simulation.created_at, 'Session planned', `Scenario: ${simulation.scenario_title}`);
  add('started', simulation.started_at, 'Recording started', 'Recorded by CyberLab');
  for (const alert of simulation.alerts) {
    const alertDescription = `Rule ${alert.rule_id} · ${alert.severity}`;
    if (alert.event_at) {
      add(`alert-${alert.alert_id}`, alert.event_at, `Alert #${alert.alert_id} occurred`, alertDescription);
    }
    if (alert.notification_at) {
      add(`notification-${alert.alert_id}`, alert.notification_at, `Notification recorded for alert #${alert.alert_id}`, 'Persisted notification timestamp');
    }
    const linkLabel = alert.match_method === 'confirmed_source'
      ? `Alert link confirmed for #${alert.alert_id}`
      : `Alert #${alert.alert_id} linked manually`;
    const linkDetail = alert.event_at
      ? `${alert.match_method} · ${alert.match_reason}`
      : `Source event time unavailable · ${alert.match_method} · ${alert.match_reason}`;
    add(`link-${alert.alert_id}`, alert.linked_at, linkLabel, linkDetail);
  }
  if (simulation.ended_at) {
    const label = simulation.status === 'cancelled' ? 'Session cancelled' : 'Recording ended';
    add('ended', simulation.ended_at, label, `Session status: ${simulation.status}`);
  }

  return events.sort((left, right) => left.sortValue - right.sortValue || left.order - right.order);
}
