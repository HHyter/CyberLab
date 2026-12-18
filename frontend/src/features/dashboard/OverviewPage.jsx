import { useEffect, useState } from 'react';
import { Activity, Bell, Server, ShieldCheck } from 'lucide-react';
import { api } from '../../services/api.js';
import { errorMessage } from '../../utils/errors.js';

/** @param {{icon: import('lucide-react').LucideIcon, label: string, value: string | number, detail: string}} props */
function Stat({ icon: Icon, label, value, detail }) {
  return <article className="slice-stat"><span className="slice-stat-icon"><Icon size={18} aria-hidden="true" focusable="false" /></span><span className="slice-muted">{label}</span><strong>{value}</strong><small>{detail}</small></article>;
}

export default function OverviewPage() {
  const [data, setData] = useState(/** @type {import('../../types').DashboardSummary | null} */ (null));
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(true);

  useEffect(() => {
    let mounted = true;
    api('/api/v1/dashboard')
      .then((result) => { if (mounted) setData(result); })
      .catch((reason) => { if (mounted) setError(errorMessage(reason, 'Dashboard data could not be loaded.')); })
      .finally(() => { if (mounted) setBusy(false); });
    return () => { mounted = false; };
  }, []);

  if (busy) return <div className="slice-state">Loading current database summary…</div>;
  if (error) return <div className="slice-alert" role="alert">{error}</div>;
  if (!data) return <div className="slice-alert" role="alert">Dashboard data is unavailable.</div>;
  const resources = data.resources || {};

  return (
    <div className="slice-page">
      <header className="slice-page-heading"><div><p className="slice-eyebrow">DATABASE SUMMARY</p><h1>Overview</h1><p className="slice-muted">Counts come from PostgreSQL. Host measurements are read from this Windows machine; VM states reflect stored records.</p></div><span className="slice-source">{data.source}</span></header>
      <div className="slice-stats">
        <Stat icon={Server} label="Persisted VMs" value={data.vms.total} detail={`${data.vms.running} running · ${data.vms.stopped} stopped · ${data.vms.unknown} unknown · ${data.vms.stale} stale`} />
        <Stat icon={Bell} label="Open alerts" value={data.alerts_open} detail={`${data.alerts_total} total records`} />
        <Stat icon={Activity} label="Host CPU" value={resources.cpu_percent == null ? 'Unavailable' : `${resources.cpu_percent}%`} detail="Measured on this Windows host" />
        <Stat icon={ShieldCheck} label="Host memory" value={resources.memory_percent == null ? 'Unavailable' : `${resources.memory_percent}%`} detail={resources.memory_used_gb == null ? 'No measurement available' : `${resources.memory_used_gb} / ${resources.memory_total_gb} GB used`} />
      </div>
      <section className="slice-panel"><h2>Data status</h2><p>VM totals come from the PostgreSQL hypervisor inventory. Unknown and stale counts stay visible instead of being inferred as powered off. Empty counts mean no matching records are currently persisted; the legacy SQLite file is not read by the running application.</p></section>
    </div>
  );
}
