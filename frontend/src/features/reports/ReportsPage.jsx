import { useEffect, useRef, useState } from 'react';
import { errorMessage } from '../../utils/errors.js';

const REPORTS = [
  { kind: 'assets', title: 'Assets', required: 'inventory:read', filter: 'Asset type (optional)' },
  { kind: 'alerts', title: 'Security alerts', required: 'security:raw:read', filter: 'Event category and severity (optional)' },
  { kind: 'incidents', title: 'Incidents', required: 'security:summary:read', filter: 'Status (optional)' },
];

/** @param {{permissions:string[]}} props */
function ReportsPage({ permissions }) {
  const [filters, setFilters] = useState(/** @type {Record<string,string>} */ ({ assets: '', alerts: '', incidents: '' }));
  const [alertCategory, setAlertCategory] = useState('');
  const [busy, setBusy] = useState('');
  const inFlightRef = useRef(false);
  const controllerRef = useRef(/** @type {AbortController|null} */ (null));
  const [error, setError] = useState('');
  const available = REPORTS.filter((report) => permissions.includes('reports:export') && permissions.includes(report.required));

  const revokeTimersRef = useRef(/** @type {Set<number>} */ (new Set()));
  const requestTimeoutRef = useRef(/** @type {number|null} */ (null));
  useEffect(() => () => {
    controllerRef.current?.abort();
    revokeTimersRef.current.forEach((timer) => window.clearTimeout(timer));
    revokeTimersRef.current.clear();
    if (requestTimeoutRef.current !== null) window.clearTimeout(requestTimeoutRef.current);
  }, []);

  /** @param {typeof REPORTS[number]} report */
  async function download(report) {
    if (inFlightRef.current) return;
    inFlightRef.current = true;
    const requestController = new AbortController();
    let timedOut = false;
    controllerRef.current = requestController;
    setBusy(report.kind);
    setError('');
    requestTimeoutRef.current = window.setTimeout(() => {
      timedOut = true;
      requestController.abort();
    }, 15_000);
    try {
      const params = new URLSearchParams();
      if (filters[report.kind]) params.set(report.kind === 'assets' ? 'asset_type' : report.kind === 'alerts' ? 'severity' : 'status', filters[report.kind]);
      if (report.kind === 'alerts' && alertCategory) params.set('event_category', alertCategory);
      const query = params.size ? `?${params.toString()}` : '';
      const response = await fetch(`/api/v1/reports/${report.kind}.csv${query}`, { credentials: 'include', headers: { Accept: 'text/csv' }, signal: requestController.signal });
      if (response.status === 401) window.dispatchEvent(new Event('cyberlab:unauthorized'));
      if (!response.ok) {
        let detail = '';
        try {
          const body = await response.json();
          detail = typeof body.detail === 'string' ? body.detail : typeof body.message === 'string' ? body.message : '';
        } catch { /* Use a generic safe error. */ }
        throw new Error(detail || `Report download failed (${response.status}).`);
      }
      const blob = await response.blob();
      if (requestController.signal.aborted) return;
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `cyberlab-${report.kind}.csv`;
      document.body.append(link);
      link.click();
      link.remove();
      const revokeTimer = window.setTimeout(() => {
        URL.revokeObjectURL(url);
        revokeTimersRef.current.delete(revokeTimer);
      }, 1_000);
      revokeTimersRef.current.add(revokeTimer);
    } catch (cause) {
      if (timedOut) setError('The report request timed out. Try again.');
      else if (!requestController.signal.aborted) setError(errorMessage(cause, 'The report could not be downloaded.'));
    } finally {
      if (requestTimeoutRef.current !== null) window.clearTimeout(requestTimeoutRef.current);
      requestTimeoutRef.current = null;
      if (controllerRef.current === requestController) controllerRef.current = null;
      inFlightRef.current = false;
      if (!requestController.signal.aborted || timedOut) setBusy('');
    }
  }

  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">DATA EXPORT</p><h1>Reports</h1><p className="slice-muted">CSV files are generated from PostgreSQL using your current permissions and supported filters. Exports are limited to 5,000 rows and successful exports are audited.</p></div></header>
    {error && <div className="slice-alert" role="alert">{error}</div>}
    {!available.length ? <section className="slice-panel"><div className="slice-state">Your role does not have permission to export reports.</div></section> : <section className="slice-panel"><div className="slice-table-wrap"><table className="slice-table"><caption className="slice-visually-hidden">Available report exports</caption><thead><tr><th scope="col">Report</th><th scope="col">Filter</th><th scope="col">Action</th></tr></thead><tbody>{available.map((report) => <tr key={report.kind}><td><strong>{report.title}</strong></td><td><label className="slice-export-filter"><span>{report.filter}</span>{report.kind === 'assets' ? <select value={filters.assets} onChange={(event) => setFilters((current) => ({ ...current, assets: event.target.value }))}><option value="">All types</option>{['server', 'workstation', 'network_device', 'security_appliance', 'other'].map((item) => <option key={item} value={item}>{item}</option>)}</select> : report.kind === 'alerts' ? <><select aria-label="Event category" value={alertCategory} onChange={(event) => setAlertCategory(event.target.value)}><option value="">All event categories</option><option value="security_event">Security event</option><option value="system_status">System status</option><option value="unclassified">Unclassified</option></select><select aria-label="Alert severity" value={filters.alerts} onChange={(event) => setFilters((current) => ({ ...current, alerts: event.target.value }))}><option value="">All severities</option>{['low', 'medium', 'high', 'critical', 'unknown'].map((item) => <option key={item} value={item}>{item}</option>)}</select></> : <select value={filters.incidents} onChange={(event) => setFilters((current) => ({ ...current, incidents: event.target.value }))}><option value="">All statuses</option>{['open', 'investigating', 'resolved', 'closed'].map((item) => <option key={item} value={item}>{item}</option>)}</select>}</label></td><td><button className="slice-button" aria-label={`Download ${report.title} CSV`} disabled={Boolean(busy)} onClick={() => void download(report)}>{busy === report.kind ? 'Generating…' : 'Download CSV'}</button></td></tr>)}</tbody></table></div></section>}
  </div>;
}

export default ReportsPage;
