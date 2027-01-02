export type Criticality = 'unknown' | 'low' | 'medium' | 'high' | 'critical';
export type AssetType = 'server' | 'workstation' | 'network_device' | 'security_appliance' | 'other';
export type VMStatus = 'running' | 'stopped' | 'paused' | 'suspended' | 'transitioning' | 'unknown' | 'unavailable';
export type VMAction = 'start' | 'graceful_shutdown' | 'suspend' | 'resume' | 'restart';
export type VMJobStatus = 'queued' | 'running' | 'succeeded' | 'failed' | 'cancelled' | 'uncertain';
export type AssetRegistrationSource = 'manual' | 'virtual_machine';

export interface AssetVMRecord {
  id: number;
  provider: string;
  provider_available: boolean;
  provider_observed_at: string | null;
  identifier: string;
  name: string;
  display_name: string | null;
  os_type: string | null;
  observed_status: VMStatus;
  raw_state: string | null;
  capabilities: string[];
  observed_at: string | null;
  stale: boolean;
  cpu_cores: number | null;
  ram_mb: number | null;
  disk_gb: number | null;
}

export interface UserPublic {
  id: number;
  username: string;
  display_name: string;
  role: string;
}

export interface UserRecord extends UserPublic {
  active: boolean;
  role_id: number;
  created_at: string;
  updated_at: string;
}

export interface AuthenticatedProfile {
  user: UserPublic;
  csrf_token: string;
  permissions: string[];
}

export interface RoleRecord {
  id: number;
  name: string;
  permissions: string[];
}

export interface PermissionRecord {
  id: number;
  code: string;
}

export interface AssetGroupRecord {
  id: number;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface AssetTagRecord {
  id: number;
  name: string;
  created_at: string;
  updated_at: string;
}

export interface AssetRecord {
  id: number;
  name: string;
  hostname: string | null;
  ip_address: string | null;
  registration_source: AssetRegistrationSource;
  asset_type: AssetType;
  criticality: Criticality;
  description: string | null;
  group_id: number | null;
  group: AssetGroupRecord | null;
  tags: AssetTagRecord[];
  owner_id: number | null;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
  linked_vm_id: number | null;
  linked_vm: AssetVMRecord | null;
}

export interface AssetForm {
  name: string;
  hostname: string;
  ip_address: string;
  asset_type: AssetType;
  criticality: Criticality;
  description: string;
  group_id: number | null;
  tag_ids: number[];
}

export interface UserForm {
  username: string;
  display_name: string;
  password: string;
  role_id: string;
}

export interface VMRecord {
  id: number;
  provider: string;
  identifier: string;
  name: string;
  display_name: string | null;
  observed_status: VMStatus;
  raw_state: string | null;
  capabilities: string[];
  observed_at: string | null;
  last_seen_at: string | null;
  stale: boolean;
  os_type: string | null;
  criticality: Criticality;
  cpu_cores: number | null;
  ram_mb: number | null;
  disk_gb: number | null;
  owner_id: number | null;
  asset: AssetRecord | null;
  created_at: string;
  updated_at: string;
}

export interface ProviderRecord {
  provider: string;
  available: boolean;
  version: string | null;
  capabilities: string[];
  reason: string | null;
}

export interface VMJobRecord {
  id: string;
  vm_id: number;
  vm_name: string;
  vm_provider: string;
  vm_identifier: string;
  vm_provider_available: boolean;
  vm_observed_status: VMStatus;
  vm_stale: boolean;
  vm_observed_at: string | null;
  action: VMAction;
  status: VMJobStatus;
  attempt_count: number;
  request_id: string;
  state_before: string | null;
  state_after: string | null;
  result: Record<string, unknown> | null;
  error_code: string | null;
  human_result: string;
  duration_ms: number | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface AuditRecord {
  id: number;
  actor_id: number | null;
  actor_username?: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  result: string;
  details_json: Record<string, unknown> | unknown[] | null;
  request_id: string | null;
  created_at: string;
}

export interface DashboardSummary {
  source: string;
  vms: { total: number; running: number; stopped: number; paused: number; suspended: number; transitioning: number; unknown: number; unavailable: number; stale: number; linked: number; unlinked: number };
  assets: { total: number; linked: number; unlinked: number };
  hypervisors: { provider: string; available: boolean; last_checked_at: string | null; last_error_code: string | null }[];
  jobs_failed: number;
  jobs_uncertain: number;
  recent_jobs: { id: string; vm_id: number; vm_name: string; provider: string; action: string; status: string; state_before: string | null; state_after: string | null; error_code: string | null; created_at: string }[];
  recent_activity: { id: number; actor_username: string | null; action: string; entity_type: string; result: string; created_at: string }[];
  alerts: {
    visible: boolean;
    open: number | null;
    total: number | null;
    source_status: string;
    last_received_at: string | null;
    by_category: { security_event: number; system_status: number; unclassified: number } | null;
    by_severity: { low: number; medium: number; high: number; critical: number; unknown: number } | null;
    by_day: { day: string; total: number }[];
  };
  alerts_open: number | null;
  alerts_total: number | null;
  incidents: { total: number; open: number; investigating: number; resolved: number; closed: number } | null;
  resources: {
    cpu_percent: number | null;
    memory_percent: number | null;
    memory_used_gb: number | null;
    memory_total_gb: number | null;
    memory_available_gb: number | null;
    captured_at: string;
    logical_cpu_count: number | null;
    storage_used_gb: number | null;
    storage_available_gb: number | null;
    storage_total_gb: number | null;
  };
}

export interface LegacyVMRecord {
  id: number | string;
  name: string;
  hypervisor: string;
  state: string;
  os: string;
  role: string;
  ip_address: string | null;
  cpu: number;
  memory_gb: number;
}

export interface LegacyAlertRecord {
  id: number | string;
  level: number;
  description: string;
  source: string;
  rule_id: string | number;
  agent: string;
  source_ip: string | null;
  created_at: string;
  status: 'open' | 'acknowledged' | string;
}

export interface LegacyAlertSource {
  source_status: 'not_configured' | 'configured_unverified' | string;
  last_received_at: string | null;
  total: number;
  open: number;
}

export interface LegacyAuditRecord {
  id: number | string;
  created_at: string;
  actor: string;
  action: string;
  target: string;
  detail: string;
}

export interface HostResourceRecord {
  cpu_percent?: number | null;
  memory_percent?: number | null;
  memory_used_gb?: number | null;
  memory_total_gb?: number | null;
  [key: string]: number | string | null | undefined;
}

export interface LegacyDashboardRecord {
  mode: string;
  resources: HostResourceRecord;
  vms: { total: number; running: number; stopped: number };
  alerts_open: number;
}

export interface NetworkAddressPlanItem {
  name: string;
  address: string;
  role: string;
}

export interface NetworkRecord {
  id: string;
  name: string;
  hypervisor?: string;
  cidr: string;
  host_ip: string;
  status: string;
  purpose: string;
  address_plan: NetworkAddressPlanItem[];
  verification_note: string;
  provenance?: string;
}

export interface ManagedNetworkRecord {
  id: number;
  name: string;
  cidr: string;
  kind: string;
  gateway: string | null;
  created_at: string;
  updated_at: string;
}

export interface ManagedNetworkInterfaceRecord {
  id: number;
  vm_id: number;
  vm_name: string;
  network_id: number;
  network_name: string;
  name: string;
  created_at: string;
}

export interface ManagedIPAddressRecord {
  id: number;
  interface_id: number;
  interface_name: string;
  vm_id: number;
  vm_name: string;
  network_id: number;
  network_name: string;
  cidr: string;
  address: string;
  created_at: string;
}

export interface NetworkPageData {
  source?: string;
  networks: NetworkRecord[];
  notice?: string;
  uplink?: NetworkUplink;
  host?: NetworkHost;
}

export interface HostMonitoringRecord {
  captured_at: string;
  cpu_percent: number | null;
  logical_cpu_count: number | null;
  memory_percent: number | null;
  memory_used_gb: number | null;
  memory_available_gb: number | null;
  memory_total_gb: number | null;
  memory_available_mb: number | null;
  storage_used_gb: number | null;
  storage_available_gb: number | null;
  storage_total_gb: number | null;
  inventory: {
    discovered_vms: number;
    observed_running_vms: number;
    fresh_running_vms: number;
    known_configured_vcpu: number | null;
    vms_with_vcpu: number;
    vms_missing_vcpu: number;
    known_configured_ram_mb: number | null;
    vms_with_ram: number;
    vms_missing_ram: number;
    known_configured_disk_gb: number | null;
    vms_with_disk: number;
    vms_missing_disk: number;
    fresh_running_known_vcpu: number | null;
    fresh_running_known_ram_mb: number | null;
  };
  hypervisors: { provider: string; available: boolean; last_checked_at: string | null; last_error_code: string | null }[];
  vms: { id: number; name: string; display_name: string | null; provider: string; observed_status: VMStatus; observed_at: string | null; stale: boolean; cpu_cores: number | null; ram_mb: number | null; disk_gb: number | null }[];
  total_vms: number;
  page: number;
  page_size: number;
}

export interface ResourceMetricRecord {
  sampled_at: string;
  cpu_pct: number | null;
  ram_pct: number | null;
  disk_pct: number | null;
  disk_path: string | null;
}

export interface ResourceMetricHistoryRecord {
  hours: number;
  total: number;
  items: ResourceMetricRecord[];
}

export interface NetworkHost {
  name: string;
  role: string;
  addresses: string[];
}

export interface NetworkUplink {
  name: string;
  note: string;
}

export interface LoginCredentials {
  username: string;
  password: string;
}

export interface ApiErrorLike extends Error {
  status?: number;
  code?: string;
}
