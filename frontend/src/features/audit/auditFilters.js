/** @param {string|null|undefined} search */
export function parseAuditEntityFilter(search) {
  const params = new URLSearchParams(search || '');
  const entityType = (params.get('entity_type') || '').trim();
  const entityId = (params.get('entity_id') || '').trim();
  return {
    entityType: entityType.length <= 80 ? entityType : '',
    entityId: entityId.length <= 128 ? entityId : '',
  };
}

/** @param {string} entityType @param {string|null} entityId */
export function auditEntityDestination(entityType, entityId) {
  if (!entityId || !/^[1-9]\d*$/.test(entityId)) return null;
  const id = Number(entityId);
  if (!Number.isSafeInteger(id) || id > 2_147_483_647) return null;
  if (entityType === 'security_alert') return `/alerts?alert_id=${id}`;
  if (entityType === 'incident') return `/incidents?incident_id=${id}`;
  return null;
}
