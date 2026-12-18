import { CircleHelp, Globe2, LockKeyhole, Network, Server, ShieldCheck } from 'lucide-react';
import './networks.css';

/** @param {{networks: import('../../types').NetworkRecord[], notice?: string, uplink?: import('../../types').NetworkUplink, host?: import('../../types').NetworkHost}} props */
function NetworksPage({ networks, notice, uplink, host }) {
  const lanes = [
    { id: 'vbox-host-only', className: 'vbox-lane' },
    { id: 'vmware-host-only', className: 'vmware-lane' },
  ];

  return <>
    <div className="network-summary">
      <div className="network-summary-icon"><Network size={20} /></div>
      <div><strong>Sơ đồ mạng CyberLab</strong><span>Dải địa chỉ theo thiết kế; xác minh adapter host-only trên máy trước khi chuyển sang live.</span></div>
      <span className="network-lock"><LockKeyhole size={14} />Cô lập có kiểm soát</span>
    </div>

    <section className="panel full-topology">
      <div className="topology-uplink"><Globe2 size={17} /><span>{uplink?.name || 'Internet / Wi-Fi'}</span></div>
      <div className="topology-dashed-link" />
      <div className="topology-host">
        <div className="topology-host-icon"><Server size={21} /></div>
        <div><strong>{host?.name || 'Windows Host'}</strong><span>CyberLab Manager</span><small>{host?.role || 'React + FastAPI + SQLite'}</small></div>
        <div className="host-addresses">{(host?.addresses || []).map((address) => <code key={address}>{address}</code>)}</div>
      </div>
      <div className="topology-branches"><i /><i /></div>
      <div className="topology-lanes">
        {lanes.map(({ id, className }) => {
          const network = networks.find((item) => item.id === id);
          if (!network) return null;
          return <div className={`topology-lane ${className}`} key={network.id}>
            <div className="topology-lane-heading"><strong>{network.name}</strong><span>{network.cidr}</span><small>Host: {network.host_ip}</small><em className={network.status === 'host-adapter-verified' ? 'adapter-verified' : ''}>{network.status === 'host-adapter-verified' ? 'Host adapter đã xác nhận' : 'Cần xác nhận adapter'}</em></div>
            <div className="topology-guests-list">
              {network.address_plan.map((guest) => <div className={`topology-guest-card ${guest.name.includes('Kali') ? 'kali-guest' : guest.name.includes('Wazuh') ? 'wazuh-guest' : guest.name.includes('CentOS') ? 'centos-guest' : guest.name.includes('Meta') ? 'meta-guest' : 'host-guest'}`} key={guest.name}>
                <strong>{guest.name}</strong><code>{guest.address}</code><span>{guest.role}</span>
              </div>)}
            </div>
            <div className="topology-lane-note"><LockKeyhole size={13} />Host-only · không nối trực tiếp sang phân đoạn còn lại</div>
          </div>;
        })}
      </div>
      <div className="topology-footer"><ShieldCheck size={15} />{uplink?.note || 'Internet/Wi-Fi chỉ là uplink của Windows Host; VM host-only không được bridge ra Internet.'}</div>
    </section>

    <div className="network-detail-grid">{networks.map((network) => <section className="panel network-detail-card" key={network.id}>
      <div className="network-detail-title"><div className={`network-card-icon ${network.id.includes('vmware') ? 'network-orange' : ''}`}><Network size={17} /></div><div><h2>{network.name}</h2><span>{network.cidr} · Host {network.host_ip}</span></div></div>
      <p>{network.purpose}</p>
      <div className="network-address-list">{network.address_plan.map((entry) => <div key={entry.name}><span><Server size={13} />{entry.name}</span><code>{entry.address}</code><small>{entry.role}</small></div>)}</div>
      <div className="network-verification-note"><ShieldCheck size={13} />{network.verification_note}</div>
    </section>)}</div>

    <div className="inline-info"><CircleHelp size={16} /><span>{notice || 'Đây là topology tham khảo; cần operator xác minh adapter và routing trên hypervisor.'}</span></div>
  </>;
}

export default NetworksPage;
