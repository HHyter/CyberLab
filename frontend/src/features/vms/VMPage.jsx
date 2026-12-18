import { Server, ShieldCheck } from 'lucide-react';
import { EmptyState, VmRow } from '../../components/ui.jsx';

/** @param {{vms: import('../../types').LegacyVMRecord[]}} props */
function VMPage({ vms }) {
  const hypervisors = [...new Set(vms.map((vm) => vm.hypervisor))];
  return <>
    <div className="section-toolbar"><div className="filter-chips"><span className="filter-chip selected">All <b>{vms.length}</b></span>{hypervisors.map((name) => <span className="filter-chip" key={name}>{name} <b>{vms.filter((vm) => vm.hypervisor === name).length}</b></span>)}</div><span className="toolbar-hint"><Server size={14} /> Records in PostgreSQL</span></div>
    <section className="panel vm-table-panel"><div className="vm-table-head"><span>VIRTUAL MACHINE</span><span>HYPERVISOR</span><span>STATUS</span><span>CONFIGURATION</span><span>OPERATIONS</span></div>{vms.map((vm) => <VmRow key={vm.id} vm={vm} readOnly />)}{!vms.length && <EmptyState text="No virtual machines have been migrated to PostgreSQL." />}</section>
    <div className="inline-info"><ShieldCheck size={16} /><span>VM lifecycle actions are unavailable in M03. Status is read from PostgreSQL and can be stale; verified provider operations are planned for M04/M05.</span></div>
  </>;
}

export default VMPage;
