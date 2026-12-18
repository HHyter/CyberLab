export type Criticality = 'unknown' | 'low' | 'medium' | 'high' | 'critical';
export type AssetType = 'server' | 'workstation' | 'network_device' | 'security_appliance' | 'other';
export type VMStatus = 'running' | 'stopped' | 'paused' | 'suspended' | 'transitioning' | 'unknown' | 'unavailable';
export type VMAction = 'start' | 'graceful_shutdown' | 'suspend' | 'resume';
export type VMJobStatus = 'queued' | 'running' | 'succeeded' | 'failed' | 'cancelled' | 'uncertain';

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

export interface AssetRecord {
  id: number;
  name: string;
  hostname: string | null;
  ip_address: string | null;
  asset_type: AssetType;
  criticality: Criticality;
  description: string | null;
  owner_id: number | null;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
  linked_vm_id: number | null;
}

export interface AssetForm {
  name: string;
  hostname: string;
  ip_address: string;
  asset_type: AssetType;
  criticality: Criticality;
  description: string;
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
  action: VMAction;
  status: VMJobStatus;
  attempt_count: number;
  request_id: string;
  state_before: string | null;
  state_after: string | null;
  result: Record<string, unknown> | null;
  error_code: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface AuditRecord {
  id: number;
  actor_id: number | null;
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
  vms: { total: number; running: number; stopped: number; unknown: number; stale: number };
  alerts_open: number;
  alerts_total: number;
  resources: {
    cpu_percent: number | null;
    memory_percent: number | null;
    memory_used_gb: number | null;
    memory_total_gb: number | null;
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
  cidr: string;
  host_ip: string;
  status: string;
  purpose: string;
  address_plan: NetworkAddressPlanItem[];
  verification_note: string;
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
