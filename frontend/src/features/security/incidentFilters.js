/** @param {string|null} value */
function parsePositiveId(value) {
  if (value === null) return { kind: 'none' };
  if (!/^[1-9]\d*$/.test(value)) return { kind: 'invalid' };
  const id = Number(value);
  return Number.isSafeInteger(id) && id <= 2_147_483_647
    ? { kind: 'valid', id }
    : { kind: 'invalid' };
}

/** @param {string|null} value */
export function parseIncidentId(value) {
  return parsePositiveId(value);
}

/** @param {string|null} value */
export function parseAlertId(value) {
  return parsePositiveId(value);
}
