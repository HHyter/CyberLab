/** @param {string | null | undefined} value */
export const formatDate = (value) => {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? value : new Intl.DateTimeFormat('vi-VN', {
    day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit',
  }).format(date);
};

/** @param {string} [state] */
export const stateLabel = (state = '') => ({
  running: 'Đang chạy', poweron: 'Đang chạy', poweredOff: 'Đã tắt', poweroff: 'Đã tắt',
  stopped: 'Đã tắt', poweringDown: 'Đang tắt', unavailable: 'Không kết nối', unknown: 'Chưa rõ',
}[state] || state);
