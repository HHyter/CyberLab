/** Run an asynchronous action at most once for a lock key.
 * @param {Set<string>} locks
 * @param {string} key
 * @param {() => Promise<unknown>} action
 */
export async function runSingleFlight(locks, key, action) {
  if (locks.has(key)) return false;
  locks.add(key);
  try {
    await action();
    return true;
  } finally {
    locks.delete(key);
  }
}

/** Run an action only after the user confirms it.
 * @param {string} message
 * @param {() => Promise<unknown>} action
 * @param {(message: string) => boolean} [confirm]
 */
export async function confirmThenRun(message, action, confirm = (text) => window.confirm(text)) {
  if (!confirm(message)) return false;
  await action();
  return true;
}

/** @type {{action: 'start'|'graceful_shutdown'|'suspend'|'resume', label: string, states: string[], capability: string}[]} */
export const VM_LIFECYCLE_ACTIONS = [
  { action: 'start', label: 'Start', states: ['stopped'], capability: 'start' },
  { action: 'graceful_shutdown', label: 'Shut down', states: ['running'], capability: 'graceful_shutdown' },
  { action: 'suspend', label: 'Suspend', states: ['running'], capability: 'suspend' },
  { action: 'resume', label: 'Resume', states: ['paused', 'suspended'], capability: 'resume' },
];

/** Return actions only for a fresh observed state, available provider, capability and permission.
 * Asset association is deliberately not part of this rule.
 * @param {{observed_status: string, capabilities: string[], stale: boolean, observed_at: string|null}} vm
 * @param {boolean} canOperate
 * @param {boolean} [providerAvailable]
 */
export function availableVmActions(vm, canOperate, providerAvailable = true) {
  if (!canOperate || !providerAvailable || vm.stale || !vm.observed_at) return [];
  return VM_LIFECYCLE_ACTIONS.filter(
    (item) => vm.capabilities.includes(item.capability) && item.states.includes(vm.observed_status),
  );
}

/** Explain an observed provider state without relying on asset association.
 * @param {{observed_status: string, raw_state?: string|null, stale?: boolean, observed_at?: string|null}} vm
 */
export function vmObservedStateExplanation(vm) {
  if (vm.stale) return 'Quan sát trạng thái đã cũ. Hãy làm mới inventory của hypervisor trước khi thao tác.';
  switch (vm.raw_state) {
    case 'listed-running': return 'VMware xác nhận máy ảo này trong danh sách đang chạy.';
    case 'powered-off-no-lock-or-suspend-state': return 'Thư mục VMX hợp lệ không có dấu khóa VMware hoặc tệp trạng thái tạm ngưng.';
    case 'suspend-state-file-present': return 'Tệp tạm ngưng được cấu hình tham chiếu tồn tại trong thư mục máy ảo.';
    case 'not-in-running-list': return 'VMware không liệt kê máy ảo đang chạy; riêng thông tin này không phân biệt được đã dừng hay tạm ngưng.';
    case 'vmware-lock-marker-present': return 'Có dấu khóa VMware; dấu này có thể thuộc máy đang chạy hoặc khóa cũ.';
    case 'suspend-state-file-missing': return 'Cấu hình tham chiếu tệp tạm ngưng nhưng không xác minh được tệp đó.';
    case 'suspend-state-path-invalid': return 'Đường dẫn tệp tạm ngưng nằm ngoài thư mục máy ảo đã xác minh.';
    case 'unreferenced-suspend-state-present': return 'Có tệp trạng thái tạm ngưng nhưng cấu hình không tham chiếu tới tệp đó.';
    case 'provider-inventory-incomplete': return 'Inventory hypervisor chưa đầy đủ nên trạng thái máy ảo vẫn chưa xác định.';
    case 'vm-state-probe-inaccessible': return 'CyberLab không thể kiểm tra an toàn dấu trạng thái VMware của máy ảo này.';
    case 'vm-state-probe-incomplete': return 'Thư mục máy ảo quá lớn để kiểm tra an toàn; trạng thái vẫn chưa xác định.';
    case 'vmx-identity-unverified': return 'Không xác minh được đường dẫn hoặc định danh cấu hình VMware.';
    default:
      if (vm.observed_status === 'unknown') return 'Hypervisor chưa xác nhận được trạng thái an toàn. Hãy làm mới inventory hoặc kiểm tra trực tiếp trong hypervisor.';
      return `Trạng thái do hypervisor báo cáo: ${vm.raw_state || vm.observed_status}.`;
  }
}

/** @param {string|null|undefined} reason */
function providerUnavailableExplanation(reason) {
  switch (reason) {
    case 'provider_missing': return 'Không tìm thấy CLI hypervisor đã cấu hình.';
    case 'provider_invalid': return 'Đường dẫn CLI hypervisor không hợp lệ.';
    case 'provider_timeout': return 'CLI hypervisor không phản hồi trong thời gian cho phép.';
    case 'provider_unsupported': return 'Phiên bản hypervisor này chưa được hỗ trợ.';
    default: return 'Không kết nối được tới CLI hypervisor đã cấu hình.';
  }
}

/** Explain why no lifecycle action is currently offered. Asset linking is intentionally irrelevant.
 * @param {{observed_status: string, raw_state?: string|null, stale?: boolean, observed_at?: string|null}} vm
 * @param {boolean} canOperate
 * @param {boolean} [providerAvailable]
 * @param {string|null} [providerReason]
 */
export function vmActionUnavailableMessage(vm, canOperate, providerAvailable = true, providerReason = null) {
  if (!canOperate) return 'Vai trò của bạn không được phép thực hiện thao tác vòng đời máy ảo.';
  if (!providerAvailable) return `${providerUnavailableExplanation(providerReason)} Hãy kiểm tra cấu hình rồi làm mới inventory.`;
  if (vm.stale || !vm.observed_at) return 'Hãy làm mới inventory hypervisor trước khi yêu cầu thao tác.';
  switch (vm.raw_state) {
    case 'not-in-running-list':
      return 'Danh sách VMware đang chạy không gồm VM đã dừng hoặc tạm ngưng. Hãy làm mới hoặc kiểm tra trong VMware trước khi thao tác.';
    case 'vmware-lock-marker-present':
      return 'Dấu khóa VMware có thể thuộc VM đang chạy hoặc khóa cũ. Hãy xác minh trong VMware Workstation trước khi thao tác.';
    case 'suspend-state-file-missing':
    case 'suspend-state-path-invalid':
    case 'unreferenced-suspend-state-present':
    case 'provider-inventory-incomplete':
    case 'vm-state-probe-inaccessible':
    case 'vm-state-probe-incomplete':
    case 'vmx-identity-unverified':
      return `${vmObservedStateExplanation(vm)} Chưa thể thao tác khi trạng thái còn mơ hồ.`;
    default:
      if (vm.observed_status === 'unknown' || vm.observed_status === 'transitioning' || vm.observed_status === 'unavailable') {
        return `${vmObservedStateExplanation(vm)} Không có thao tác phù hợp với trạng thái này.`;
      }
      return 'Hypervisor không xác nhận thao tác an toàn cho trạng thái hiện tại.';
  }
}
