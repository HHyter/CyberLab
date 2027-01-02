const AGENT_ID_MAX = 2_147_483_647;
const EVENT_CATEGORIES = new Set(['security_event', 'system_status', 'unclassified']);

/** @param {string} value */
export function isValidPositiveId(value) {
  if (!value) return true;
  return /^\d+$/.test(value) && Number(value) >= 1 && Number(value) <= AGENT_ID_MAX;
}

/** @param {string} value */
export function isValidAgentId(value) {
  return isValidPositiveId(value);
}

/** @param {string} search */
export function parseAlertFilters(search) {
  const parameters = new URLSearchParams(search);
  const alertId = parameters.get('alert_id') || '';
  const eventCategory = parameters.get('event_category') || '';
  return {
    alertId: isValidPositiveId(alertId) ? alertId : '',
    severity: '',
    eventCategory: EVENT_CATEGORIES.has(eventCategory) ? eventCategory : '',
    agentId: '',
    ruleId: '',
    sourceIp: '',
    fromAt: '',
    toAt: '',
  };
}
