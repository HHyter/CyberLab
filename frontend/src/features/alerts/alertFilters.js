const AGENT_ID_MAX = 2_147_483_647;

/** @param {string} value */
export function isValidPositiveId(value) {
  if (!value) return true;
  return /^\d+$/.test(value) && Number(value) >= 1 && Number(value) <= AGENT_ID_MAX;
}

/** @param {string} value */
export function isValidAgentId(value) {
  return isValidPositiveId(value);
}
