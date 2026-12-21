import { useCallback, useEffect, useRef, useState } from 'react';
import { CircleHelp, Globe2, Network, Server } from 'lucide-react';
import { api } from '../../services/api.js';
import { errorMessage, isAbortError } from '../../utils/errors.js';
import { confirmThenRun, runSingleFlight } from '../../utils/actions.js';
import './networks.css';

const EMPTY_NETWORK = { name: '', cidr: '', kind: 'isolated', gateway: '' };
const EMPTY_INTERFACE = { vm_id: '', network_id: '', name: '' };
const EMPTY_IP = { interface_id: '', address: '' };

/** @param {{permissions: string[]}} props */
function NetworksPage({ permissions }) {
  const [declared, setDeclared] = useState(/** @type {import('../../types').NetworkPageData|null} */ (null));
  const [networks, setNetworks] = useState(/** @type {import('../../types').ManagedNetworkRecord[]} */ ([]));
  const [interfaces, setInterfaces] = useState(/** @type {import('../../types').ManagedNetworkInterfaceRecord[]} */ ([]));
  const [addresses, setAddresses] = useState(/** @type {import('../../types').ManagedIPAddressRecord[]} */ ([]));
  const [vms, setVms] = useState(/** @type {import('../../types').VMRecord[]} */ ([]));
  const [networkForm, setNetworkForm] = useState(EMPTY_NETWORK);
  const [editingNetworkId, setEditingNetworkId] = useState(/** @type {number|null} */ (null));
  const [interfaceForm, setInterfaceForm] = useState(EMPTY_INTERFACE);
  const [editingInterfaceId, setEditingInterfaceId] = useState(/** @type {number|null} */ (null));
  const [ipForm, setIpForm] = useState(EMPTY_IP);
  const [editingIpId, setEditingIpId] = useState(/** @type {number|null} */ (null));
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const inFlightRef = useRef(new Set());
  const canManage = permissions.includes('networks:manage');

  const load = useCallback(/** @param {AbortSignal} [signal] */ async (signal) => {
    setLoading(true);
    try {
      const [declarations, networkPage, interfacePage, addressPage, vmPage] = await Promise.all([
        api('/api/networks', { signal }),
        api('/api/v1/networks?page=1&page_size=100', { signal }),
        api('/api/v1/interfaces?page=1&page_size=100', { signal }),
        api('/api/v1/ip-addresses?page=1&page_size=100', { signal }),
        api('/api/v1/inventory/vms?page=1&page_size=100', { signal }),
      ]);
      setDeclared({ source: declarations.source, networks: declarations.items || [], notice: declarations.notice, uplink: declarations.uplink, host: declarations.host });
      setNetworks(networkPage.items); setInterfaces(interfacePage.items); setAddresses(addressPage.items); setVms(vmPage.items); setError('');
    } catch (reason) { if (!isAbortError(reason)) setError(errorMessage(reason, 'Could not load network inventory.')); }
    finally { if (!signal?.aborted) setLoading(false); }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal);
    return () => controller.abort();
  }, [load]);

  function resetNetwork() { setNetworkForm(EMPTY_NETWORK); setEditingNetworkId(null); }

  /** @param {import('../../types').ManagedNetworkRecord} network */
  function beginEditNetwork(network) {
    setNetworkForm({ name: network.name, cidr: network.cidr, kind: network.kind, gateway: network.gateway || '' });
    setEditingNetworkId(network.id); setError(''); setNotice('');
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function saveNetwork(event) {
    event.preventDefault();
    await runSingleFlight(inFlightRef.current, 'network-save', async () => {
      setBusy('network-save'); setError(''); setNotice('');
      try {
        await api(editingNetworkId ? `/api/v1/networks/${editingNetworkId}` : '/api/v1/networks', {
          method: editingNetworkId ? 'PATCH' : 'POST',
          body: JSON.stringify({ ...networkForm, gateway: networkForm.gateway.trim() || null }),
        });
        setNotice(editingNetworkId ? 'Network record updated.' : 'Network record created.'); resetNetwork(); await load();
      } catch (reason) { setError(errorMessage(reason, 'Network record could not be saved.')); }
      finally { setBusy(''); }
    });
  }

  /** @param {import('../../types').ManagedNetworkRecord} network */
  async function deleteNetwork(network) {
    await runSingleFlight(inFlightRef.current, `network-delete:${network.id}`, async () => {
      await confirmThenRun(`Delete the CyberLab record for ${network.name}? This does not change any host, VM or hypervisor network setting.`, async () => {
        setBusy(`network-delete:${network.id}`); setError(''); setNotice('');
        try { await api(`/api/v1/networks/${network.id}`, { method: 'DELETE' }); setNotice('Network inventory record deleted.'); await load(); }
        catch (reason) { setError(errorMessage(reason, 'Network record could not be deleted.')); }
        finally { setBusy(''); }
      });
    });
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function saveInterface(event) {
    event.preventDefault();
    await runSingleFlight(inFlightRef.current, 'interface-create', async () => {
      setBusy('interface-create'); setError(''); setNotice('');
      try {
        await api(editingInterfaceId ? `/api/v1/interfaces/${editingInterfaceId}` : '/api/v1/interfaces', {
          method: editingInterfaceId ? 'PATCH' : 'POST',
          body: JSON.stringify(editingInterfaceId ? { name: interfaceForm.name } : { ...interfaceForm, vm_id: Number(interfaceForm.vm_id), network_id: Number(interfaceForm.network_id) }),
        });
        setInterfaceForm(EMPTY_INTERFACE); setEditingInterfaceId(null); setNotice(editingInterfaceId ? 'Interface inventory record updated.' : 'Interface inventory record created.'); await load();
      } catch (reason) { setError(errorMessage(reason, 'Interface record could not be saved.')); }
      finally { setBusy(''); }
    });
  }

  /** @param {import('../../types').ManagedNetworkInterfaceRecord} item */
  function beginEditInterface(item) {
    setEditingInterfaceId(item.id);
    setInterfaceForm({ vm_id: String(item.vm_id), network_id: String(item.network_id), name: item.name });
    setError(''); setNotice('');
  }

  /** @param {import('../../types').ManagedNetworkInterfaceRecord} item */
  async function deleteInterface(item) {
    await runSingleFlight(inFlightRef.current, `interface-delete:${item.id}`, async () => {
      await confirmThenRun(`Delete interface ${item.name} from CyberLab inventory? Assigned IP records must be removed first. No VM adapter will be changed.`, async () => {
        setBusy(`interface-delete:${item.id}`); setError(''); setNotice('');
        try { await api(`/api/v1/interfaces/${item.id}`, { method: 'DELETE' }); setNotice('Interface inventory record deleted.'); await load(); }
        catch (reason) { setError(errorMessage(reason, 'Interface record could not be deleted.')); }
        finally { setBusy(''); }
      });
    });
  }

  /** @param {import('react').FormEvent<HTMLFormElement>} event */
  async function saveAddress(event) {
    event.preventDefault();
    await runSingleFlight(inFlightRef.current, 'ip-save', async () => {
      setBusy('ip-save'); setError(''); setNotice('');
      try {
        await api(editingIpId ? `/api/v1/ip-addresses/${editingIpId}` : '/api/v1/ip-addresses', {
          method: editingIpId ? 'PATCH' : 'POST',
          body: JSON.stringify(editingIpId ? { address: ipForm.address } : { interface_id: Number(ipForm.interface_id), address: ipForm.address }),
        });
        setIpForm(EMPTY_IP); setEditingIpId(null); setNotice(editingIpId ? 'IP inventory record updated.' : 'IP inventory record created.'); await load();
      } catch (reason) { setError(errorMessage(reason, 'IP address could not be saved.')); }
      finally { setBusy(''); }
    });
  }

  /** @param {import('../../types').ManagedIPAddressRecord} item */
  function beginEditAddress(item) { setEditingIpId(item.id); setIpForm({ interface_id: String(item.interface_id), address: item.address }); setError(''); setNotice(''); }

  /** @param {import('../../types').ManagedIPAddressRecord} item */
  async function deleteAddress(item) {
    await runSingleFlight(inFlightRef.current, `ip-delete:${item.id}`, async () => {
      await confirmThenRun(`Delete ${item.address} from the CyberLab inventory? The VM configuration will not be changed.`, async () => {
        setBusy(`ip-delete:${item.id}`); setError(''); setNotice('');
        try { await api(`/api/v1/ip-addresses/${item.id}`, { method: 'DELETE' }); setNotice('IP inventory record deleted.'); await load(); }
        catch (reason) { setError(errorMessage(reason, 'IP address could not be deleted.')); }
        finally { setBusy(''); }
      });
    });
  }

  return <div className="slice-page">
    <header className="slice-page-heading"><div><p className="slice-eyebrow">NETWORK INVENTORY</p><h1>Lab networks</h1><p className="slice-muted">CyberLab stores declared network inventory only. It does not configure adapters, routes, firewall rules or isolation.</p></div><div className="slice-heading-actions"><span className="slice-source">Persisted PostgreSQL inventory</span><button className="slice-button" onClick={() => load()} disabled={loading}>Refresh</button></div></header>
    {error && <div className="slice-alert" role="alert">{error}</div>}{notice && <div className="slice-success" role="status">{notice}</div>}
    {declared && <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Host and uplink declaration</h2><p>These values are static documentation, not live network measurements.</p></div></div><div className="slice-network-summary"><article><Globe2 size={18} aria-hidden="true" /><div><strong>{declared.uplink?.name || 'Uplink not declared'}</strong><small>{declared.uplink?.note || 'No uplink note is configured.'}</small></div></article><article><Server size={18} aria-hidden="true" /><div><strong>{declared.host?.name || 'Host not declared'}</strong><small>{declared.host?.role || 'Host role is not declared.'}</small>{declared.host?.addresses?.map((address) => <code key={address}>{address}</code>)}</div></article></div>{declared.networks.length ? <div className="slice-network-grid">{declared.networks.map((network) => <article className="slice-panel" key={network.id}><div className="slice-panel-heading"><div><h3><Network size={16} aria-hidden="true" /> {network.name}</h3><p>{network.hypervisor} · {network.cidr}</p></div><span className="slice-status is-disabled">Declared topology</span></div><p>{network.purpose}</p><p className="slice-network-note"><CircleHelp size={14} aria-hidden="true" />{network.verification_note}</p></article>)}</div> : <p className="slice-state">No static topology declaration is configured.</p>}</section>}
    {canManage && <section className="slice-panel"><div className="slice-panel-heading"><div><h2>{editingNetworkId ? 'Edit network inventory' : 'Register network'}</h2><p>Use a canonical CIDR. Gateway and assigned addresses must be inside that subnet.</p></div>{editingNetworkId && <button className="slice-button" type="button" onClick={resetNetwork}>Cancel</button>}</div><form className="slice-form slice-network-form" onSubmit={saveNetwork}><label>Name<input required maxLength={120} value={networkForm.name} onChange={(event) => setNetworkForm({ ...networkForm, name: event.target.value })} /></label><label>CIDR<input required maxLength={43} value={networkForm.cidr} onChange={(event) => setNetworkForm({ ...networkForm, cidr: event.target.value })} placeholder="192.0.2.0/24" /></label><label>Kind<input required maxLength={32} value={networkForm.kind} onChange={(event) => setNetworkForm({ ...networkForm, kind: event.target.value })} placeholder="isolated, NAT, host-only" /></label><label>Gateway<input value={networkForm.gateway} onChange={(event) => setNetworkForm({ ...networkForm, gateway: event.target.value })} placeholder="Optional IPv4 or IPv6" /></label><button className="slice-primary" disabled={busy === 'network-save'}>{busy === 'network-save' ? 'Saving…' : editingNetworkId ? 'Save network' : 'Create network'}</button></form></section>}
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>Persisted networks</h2><p>Values are records in CyberLab and do not prove live reachability or isolation.</p></div><span className="slice-count">{networks.length} records</span></div>{loading && !networks.length ? <div className="slice-state" role="status">Loading network inventory…</div> : !networks.length ? <div className="slice-state">No persisted network records found.</div> : <div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>Name</th><th>CIDR</th><th>Kind</th><th>Gateway</th>{canManage && <th>Actions</th>}</tr></thead><tbody>{networks.map((network) => <tr key={network.id}><td>{network.name}</td><td><code>{network.cidr}</code></td><td>{network.kind}</td><td>{network.gateway || '—'}</td>{canManage && <td><div className="slice-row-actions"><button className="slice-link" onClick={() => beginEditNetwork(network)}>Edit</button><button className="slice-link danger" disabled={busy === `network-delete:${network.id}`} onClick={() => deleteNetwork(network)}>Delete</button></div></td>}</tr>)}</tbody></table></div>}</section>
    {canManage && <section className="slice-panel"><div className="slice-panel-heading"><div><h2>{editingInterfaceId ? 'Edit VM interface inventory' : 'Register VM interface'}</h2><p>This links an existing VM inventory record to a declared network; it does not add or change a VM adapter.</p></div>{editingInterfaceId && <button className="slice-button" type="button" onClick={() => { setEditingInterfaceId(null); setInterfaceForm(EMPTY_INTERFACE); }}>Cancel</button>}</div><form className="slice-form slice-network-form" onSubmit={saveInterface}><label>VM inventory<select required disabled={Boolean(editingInterfaceId)} value={interfaceForm.vm_id} onChange={(event) => setInterfaceForm({ ...interfaceForm, vm_id: event.target.value })}><option value="">Select a VM</option>{vms.map((vm) => <option key={vm.id} value={vm.id}>{vm.display_name || vm.name} · {vm.provider}</option>)}</select></label><label>Network<select required disabled={Boolean(editingInterfaceId)} value={interfaceForm.network_id} onChange={(event) => setInterfaceForm({ ...interfaceForm, network_id: event.target.value })}><option value="">Select a network</option>{networks.map((network) => <option key={network.id} value={network.id}>{network.name} · {network.cidr}</option>)}</select></label><label>Interface label<input required maxLength={128} value={interfaceForm.name} onChange={(event) => setInterfaceForm({ ...interfaceForm, name: event.target.value })} placeholder="eth0" /></label><button className="slice-primary" disabled={busy === 'interface-create' || (!editingInterfaceId && (!networks.length || !vms.length))}>{busy === 'interface-create' ? 'Saving…' : editingInterfaceId ? 'Save interface' : 'Register interface'}</button></form><div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>VM</th><th>Interface</th><th>Network</th><th>Actions</th></tr></thead><tbody>{interfaces.map((item) => <tr key={item.id}><td>{item.vm_name}</td><td>{item.name}</td><td>{item.network_name}</td><td><div className="slice-row-actions"><button className="slice-link" onClick={() => beginEditInterface(item)}>Edit</button><button className="slice-link danger" disabled={busy === `interface-delete:${item.id}`} onClick={() => deleteInterface(item)}>Delete record</button></div></td></tr>)}{interfaces.length === 0 && <tr><td colSpan={4}>No interface inventory records.</td></tr>}</tbody></table></div></section>}
    <section className="slice-panel"><div className="slice-panel-heading"><div><h2>IP address inventory</h2><p>Addresses are checked against the selected network's CIDR. Saving a record does not configure the guest OS.</p></div></div>{canManage && <form className="slice-form slice-network-form" onSubmit={saveAddress}><label>Interface<select required disabled={Boolean(editingIpId)} value={ipForm.interface_id} onChange={(event) => setIpForm({ ...ipForm, interface_id: event.target.value })}><option value="">Select an interface</option>{interfaces.map((item) => <option key={item.id} value={item.id}>{item.vm_name} · {item.name} · {item.network_name}</option>)}</select></label><label>IP address<input required value={ipForm.address} onChange={(event) => setIpForm({ ...ipForm, address: event.target.value })} placeholder="192.0.2.10 or 2001:db8::10" /></label><button className="slice-primary" disabled={busy === 'ip-save' || !interfaces.length}>{busy === 'ip-save' ? 'Saving…' : editingIpId ? 'Save IP' : 'Register IP'}</button>{editingIpId && <button className="slice-button" type="button" onClick={() => { setEditingIpId(null); setIpForm(EMPTY_IP); }}>Cancel edit</button>}</form>}<div className="slice-table-wrap"><table className="slice-table"><thead><tr><th>VM</th><th>Interface</th><th>IP</th><th>Network</th>{canManage && <th>Actions</th>}</tr></thead><tbody>{addresses.map((item) => <tr key={item.id}><td>{item.vm_name}</td><td>{item.interface_name}</td><td><code>{item.address}</code></td><td>{item.network_name} · {item.cidr}</td>{canManage && <td><div className="slice-row-actions"><button className="slice-link" onClick={() => beginEditAddress(item)}>Edit IP</button><button className="slice-link danger" disabled={busy === `ip-delete:${item.id}`} onClick={() => deleteAddress(item)}>Delete</button></div></td>}</tr>)}{addresses.length === 0 && <tr><td colSpan={canManage ? 5 : 4}>No IP address inventory records.</td></tr>}</tbody></table></div></section>
    <div className="slice-inline-note"><CircleHelp size={16} aria-hidden="true" /><span>{declared?.notice || 'Network inventory is documentation for CyberLab workflows only. No host, firewall, route, adapter or VM power state has been changed.'}</span></div>
  </div>;
}

export default NetworksPage;
