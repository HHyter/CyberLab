import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { isValidAgentId, isValidPositiveId, parseAlertFilters } from '../alerts/alertFilters.js';
import { auditEntityDestination, parseAuditEntityFilter } from '../audit/auditFilters.js';
import { parseAlertId, parseIncidentId } from './incidentFilters.js';

const pages = [
  ['Security agents', new URL('./SecurityAgentsPage.jsx', import.meta.url), 'agent từ PostgreSQL'],
  ['Security alerts', new URL('../alerts/AlertsPage.jsx', import.meta.url), 'cảnh báo từ PostgreSQL'],
  ['Incidents', new URL('./IncidentsPage.jsx', import.meta.url), 'incidents từ PostgreSQL'],
  ['Policies', new URL('./PoliciesPage.jsx', import.meta.url), 'policies từ PostgreSQL'],
];

for (const [name, source, loadingText] of pages) {
  test(`${name} source declares an accessible loading state and PostgreSQL origin`, async () => {
    const markup = await readFile(source, 'utf8');
    assert.match(markup, /role="status"/);
    assert.ok(markup.includes(loadingText));
    assert.match(markup, /Đang tải .* từ PostgreSQL/);
  });
}

test('incident metadata edit calls the controlled PATCH contract', async () => {
  const source = await readFile(new URL('./IncidentsPage.jsx', import.meta.url), 'utf8');
  assert.match(source, /method: 'PATCH'/);
  assert.match(source, /\/api\/v1\/incidents\/\$\{detail\.id\}/);
  assert.match(source, /title: editTitle\.trim\(\)/);
  assert.match(source, /priority: editPriority/);
});

test('viewer incident page uses summary-only API access and hides analyst workflow', async () => {
  const page = await readFile(new URL('./IncidentsPage.jsx', import.meta.url), 'utf8');
  const app = await readFile(new URL('../../App.jsx', import.meta.url), 'utf8');
  assert.match(app, /id: 'incidents',[^\n]*permission: 'security:summary:read'/);
  assert.match(app, /<IncidentsPage canManage=\{permissions\.includes\('incidents:manage'\)\} canReadAudit=\{permissions\.includes\('audit:read'\)\} locationSearch=\{locationSearch\} \/>/);
  assert.match(page, /const \[pageData, assigneeData\] = canManage/);
  assert.match(page, /\{canManage && <section className="slice-panel">/);
  assert.match(page, /\{canManage && <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Chi tiết/);
});

test('security text is rendered through React text nodes without raw HTML injection', async () => {
  for (const url of [new URL('./IncidentsPage.jsx', import.meta.url), new URL('../alerts/AlertsPage.jsx', import.meta.url)]) {
    const source = await readFile(url, 'utf8');
    assert.doesNotMatch(source, /dangerouslySetInnerHTML/);
  }
});

test('shared confirmation dialog exposes its message and contains keyboard focus', async () => {
  const source = await readFile(new URL('../../components/ui/Dialog.jsx', import.meta.url), 'utf8');
  assert.match(source, /aria-labelledby=\{titleId\}/);
  assert.match(source, /aria-describedby=\{description \? descriptionId : undefined\}/);
  assert.match(source, /description=\{message\}/);
  assert.match(source, /document\.addEventListener\('keydown', handleTabKey, true\)/);
  assert.match(source, /event\.shiftKey && \(active === first \|\| active === dialog\)/);
  assert.match(source, /!dialog\.contains\(active\)/);
  assert.match(source, /previouslyFocusedRef/);
  assert.match(source, /previouslyFocused\.focus\(\)/);
  assert.match(source, /returnFocusTarget/);
  assert.match(source, /return closeAndRestoreFocus/);
});

test('canceling policy deactivation or incident closure returns before the mutation request', async () => {
  const policy = await readFile(new URL('./PoliciesPage.jsx', import.meta.url), 'utf8');
  const incidents = await readFile(new URL('./IncidentsPage.jsx', import.meta.url), 'utf8');
  const policyGuard = policy.indexOf("if (policy.enabled && !draft.enabled && !window.confirm(");
  const policyMutation = policy.indexOf("await api(`/api/v1/policies/${policy.id}`, {");
  assert.ok(policyGuard >= 0 && policyMutation > policyGuard, 'policy disable must confirm before PATCH');
  assert.match(policy.slice(policyGuard, policyMutation), /\) return;/);

  const incidentGuard = incidents.indexOf("if (target === 'closed' && !window.confirm(");
  const incidentMutation = incidents.indexOf("await api(`/api/v1/incidents/${current.id}/transition`, {");
  assert.ok(incidentGuard >= 0 && incidentMutation > incidentGuard, 'incident close must confirm before POST');
  assert.match(incidents.slice(incidentGuard, incidentMutation), /\) return;/);
});

test('alert triage guards against duplicate in-flight mutations per alert', async () => {
  const source = await readFile(new URL('../alerts/AlertsPage.jsx', import.meta.url), 'utf8');
  assert.match(source, /const triageInFlightRef = useRef\(new Set\(\)\)/);
  assert.match(source, /if \(triageInFlightRef\.current\.has\(id\)\) return/);
  assert.match(source, /triageInFlightRef\.current\.add\(id\)/);
  assert.match(source, /triageInFlightRef\.current\.delete\(id\)/);
});

test('alert filter controls use the documented bounded REST query parameters', async () => {
  const source = await readFile(new URL('../alerts/AlertsPage.jsx', import.meta.url), 'utf8');
  for (const parameter of ['triage_status', 'alert_id', 'severity', 'event_category', 'agent_id', 'rule_id', 'source_ip', 'from', 'to']) {
    assert.ok(source.includes(`query.set('${parameter}'`), `missing ${parameter} filter mapping`);
  }
  assert.match(source, /type="datetime-local"/);
  assert.match(source, /maxLength=\{80\}/);
  assert.ok(source.includes('parseAlertFilters(window.location.search)'));
  assert.ok(source.includes('useState(() => parseAlertFilters(window.location.search))'));
  assert.match(source, /System status/);
  assert.match(source, /Unclassified/);
});

test('Dashboard separates event categories and links each category to Alerts', async () => {
  const source = await readFile(new URL('../dashboard/OverviewPage.jsx', import.meta.url), 'utf8');
  assert.ok(source.includes('data.alerts.by_category'));
  assert.ok(source.includes('Wazuh event activity'));
  assert.ok(source.includes('/alerts?event_category=${encodeURIComponent(category)}'));
  assert.ok(source.includes('Daily persisted Wazuh event totals'));
});

test('alert deep links initialize only supported event categories and bounded alert IDs', () => {
  assert.deepEqual(parseAlertFilters('?event_category=system_status&alert_id=12'), {
    alertId: '12', severity: '', eventCategory: 'system_status', agentId: '', ruleId: '', sourceIp: '', fromAt: '', toAt: '',
  });
  assert.equal(parseAlertFilters('?event_category=untrusted&alert_id=0').eventCategory, '');
  assert.equal(parseAlertFilters('?event_category=untrusted&alert_id=0').alertId, '');
});

test('CSV alert reports can filter event category and keep explicit severity controls', async () => {
  const source = await readFile(new URL('../reports/ReportsPage.jsx', import.meta.url), 'utf8');
  assert.match(source, /params\.set\('event_category', alertCategory\)/);
  assert.match(source, /aria-label="Event category"/);
  assert.match(source, /aria-label="Alert severity"/);
});

test('agent alert filter accepts only positive 32-bit integer IDs', () => {
  assert.equal(isValidAgentId(''), true);
  assert.equal(isValidAgentId('1'), true);
  assert.equal(isValidAgentId('2147483647'), true);
  for (const value of ['0', '-1', '1.5', 'agent', '2147483648']) {
    assert.equal(isValidAgentId(value), false, 'unexpected agent ID accepted: ' + value);
  }
});

test('linked alert ID filter accepts only positive 32-bit integer IDs', () => {
  assert.equal(isValidPositiveId(''), true);
  assert.equal(isValidPositiveId('1'), true);
  assert.equal(isValidPositiveId('2147483647'), true);
  for (const value of ['0', '-1', '1.5', 'alert', '2147483648']) {
    assert.equal(isValidPositiveId(value), false, 'unexpected alert ID accepted: ' + value);
  }
});

test('notification links preserve exact incident and alert IDs and the app retains query strings', async () => {
  const notification = await readFile(new URL('../notifications/NotificationCenter.jsx', import.meta.url), 'utf8');
  const app = await readFile(new URL('../../App.jsx', import.meta.url), 'utf8');
  const incidents = await readFile(new URL('./IncidentsPage.jsx', import.meta.url), 'utf8');
  assert.match(notification, /navigate\(`\/incidents\?incident_id=\$\{item\.incident_id\}`\)/);
  assert.match(notification, /navigate\(`\/alerts\?alert_id=\$\{item\.alert_id\}`\)/);
  assert.match(notification, /View incident #\{toast\.incident_id\}/);
  assert.match(notification, /View alert #\{toast\.alert_id\}/);
  assert.match(notification, /Alerts without an incident do not appear here/);
  assert.match(app, /candidate\.search/);
  assert.match(incidents, /query\.set\('incident_id', String\(incidentFilterId\)\)/);
  assert.match(incidents, /api\(`\/api\/v1\/incidents\/\$\{incidentFilterId\}`/);
});

test('incident notification filter accepts only positive bounded 32-bit IDs', () => {
  assert.deepEqual(parseIncidentId(null), { kind: 'none' });
  assert.deepEqual(parseIncidentId('1'), { kind: 'valid', id: 1 });
  assert.deepEqual(parseIncidentId('2147483647'), { kind: 'valid', id: 2147483647 });
  for (const value of ['', '0', '-1', '1.5', 'abc', '2147483648', '01']) {
    assert.deepEqual(parseIncidentId(value), { kind: 'invalid' });
  }
});

test('alert-linked incident creation accepts only a bounded positive alert ID and uses the create API contract', async () => {
  assert.deepEqual(parseAlertId(null), { kind: 'none' });
  assert.deepEqual(parseAlertId('42'), { kind: 'valid', id: 42 });
  for (const value of ['', '0', '-1', '1.5', 'x', '2147483648']) {
    if (value === '') continue;
    assert.deepEqual(parseAlertId(value), { kind: 'invalid' });
  }
  const alerts = await readFile(new URL('../alerts/AlertsPage.jsx', import.meta.url), 'utf8');
  const incidents = await readFile(new URL('./IncidentsPage.jsx', import.meta.url), 'utf8');
  const app = await readFile(new URL('../../App.jsx', import.meta.url), 'utf8');
  assert.match(alerts, /canManageIncidents && selectedAlert/);
  assert.match(alerts, /href=\{`\/incidents\?alert_id=\$\{selectedAlert\.id\}`\}/);
  assert.match(app, /canManageIncidents=\{permissions\.includes\('incidents:manage'\)\}/);
  assert.match(incidents, /parseAlertId\(new URLSearchParams\(locationSearch\)\.get\('alert_id'\)\)/);
  assert.match(incidents, /alert_id: parsedAlertId\.id/);
  assert.match(incidents, /Alert ID liên quan \(không bắt buộc\)/);
});

test('alerts preserve source freshness, provenance and ingest timestamps', async () => {
  const source = await readFile(new URL('../alerts/AlertsPage.jsx', import.meta.url), 'utf8');
  assert.match(source, /source\?\.source_status === 'stale'/);
  assert.match(source, /alert\.manager_key/);
  assert.match(source, /alert\.ingested_at/);
});

test('audit page sends entity ID with its other exact filters and supports security entity types', async () => {
  const source = await readFile(new URL('../audit/AuditLogsPage.jsx', import.meta.url), 'utf8');
  for (const parameter of ['actor_id', 'action', 'entity_type', 'entity_id', 'result', 'from', 'to']) {
    assert.ok(source.includes(`query.set('${parameter}'`), `missing ${parameter} audit filter mapping`);
  }
  assert.match(source, /Actor user ID/);
  assert.match(source, /type="datetime-local"/);
  assert.match(source, /toISOString\(\)/);
  assert.match(source, /fromDate > toDate/);
  assert.match(source, /2147483647/);
  for (const entity of ['network', 'network_interface', 'ip_address', 'security_alert', 'incident', 'notification']) assert.ok(source.includes(`'${entity}'`));
  for (const action of ['networks.create', 'interfaces.create', 'ip_addresses.create']) assert.ok(source.includes(`'${action}'`));
});

test('audit filters load from deep links and only navigate to bounded security entity IDs', () => {
  assert.deepEqual(parseAuditEntityFilter('?entity_type=security_alert&entity_id=42'), { entityType: 'security_alert', entityId: '42' });
  assert.deepEqual(parseAuditEntityFilter(`?entity_type=${'x'.repeat(81)}&entity_id=${'y'.repeat(129)}`), { entityType: '', entityId: '' });
  assert.equal(auditEntityDestination('security_alert', '42'), '/alerts?alert_id=42');
  assert.equal(auditEntityDestination('incident', '73'), '/incidents?incident_id=73');
  for (const value of [null, '', '0', '-1', '1.5', '2/../users', '2147483648']) {
    assert.equal(auditEntityDestination('incident', value), null);
  }
  assert.equal(auditEntityDestination('user', '42'), null);
});

test('alert detail drawer uses an authorized safe API response and accessible dialog', async () => {
  const source = await readFile(new URL('../alerts/AlertsPage.jsx', import.meta.url), 'utf8');
  assert.match(source, /import \{ Dialog \} from/);
  assert.match(source, /\/api\/v1\/security\/alerts\/\$\{alertId\}/);
  assert.match(source, /aria-label=\{`View details for alert \$\{alert\.id\}`\}/);
  assert.match(source, /<Dialog open=\{selectedAlertId !== null\}/);
  assert.match(source, /role="status">Loading alert details/);
  assert.match(source, /raw source payload is not exposed/);
  assert.doesNotMatch(source, /raw_json|raw_sha256/);
  assert.match(source, /canReadAudit && selectedAlert/);
  assert.match(source, /entity_type=security_alert&entity_id=\$\{selectedAlert\.id\}/);
});

test('incident timeline names the actor and linked alerts navigate to an exact alert filter', async () => {
  const source = await readFile(new URL('./IncidentsPage.jsx', import.meta.url), 'utf8');
  const alerts = await readFile(new URL('../alerts/AlertsPage.jsx', import.meta.url), 'utf8');
  assert.match(source, /Actor \{entry\.actor_id \? `#\$\{entry\.actor_id\}` : 'System'\}/);
  assert.match(source, /timeZone: 'UTC', timeZoneName: 'short'/);
  assert.match(source, /displayUtcTime\(entry\.created_at\)/);
  assert.match(source, /href=\{`\/alerts\?alert_id=\$\{id\}`\}/);
  assert.match(source, /canReadAudit && <p><a className="slice-link" href=\{`\/audit\?entity_type=incident&entity_id=\$\{detail\.id\}`\}/);
  assert.match(alerts, /query\.set\('alert_id', filters\.alertId\)/);
  assert.match(alerts, /parseAlertFilters\(window\.location\.search\)/);
});
