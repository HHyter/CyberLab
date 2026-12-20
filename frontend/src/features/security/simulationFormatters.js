const UNKNOWN_VALUE = 'Unknown';

/**
 * Format an API timestamp in UTC so display never depends on the browser's locale timezone.
 * @param {string|null|undefined} value
 */
export function formatSimulationTimestamp(value) {
  if (!value) return UNKNOWN_VALUE;
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return UNKNOWN_VALUE;
  const formatted = new Intl.DateTimeFormat('en-GB', {
    year: 'numeric',
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
    timeZone: 'UTC',
  }).format(date);
  return `${formatted} UTC`;
}
