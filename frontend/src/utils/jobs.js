const OBSERVATION_MAX_AGE_MS = 2 * 60 * 1000;
const CONCRETE_STATES = new Set(['running', 'stopped', 'paused', 'suspended']);

/**
 * Show manual close only after a fresh provider observation newer than the
 * uncertain job. The API repeats these checks and remains authoritative.
 * @param {import('../types').VMJobRecord} job
 * @param {number} [nowMs]
 */
export function canCloseUnconfirmedJob(job, nowMs = Date.now()) {
  if (job.status !== 'uncertain' || !job.vm_provider_available || job.vm_stale || !job.finished_at || !job.vm_observed_at) return false;
  const finishedAt = Date.parse(job.finished_at);
  const observedAt = Date.parse(job.vm_observed_at);
  return CONCRETE_STATES.has(job.vm_observed_status)
    && Number.isFinite(finishedAt)
    && Number.isFinite(observedAt)
    && observedAt > finishedAt
    && observedAt <= nowMs
    && nowMs - observedAt <= OBSERVATION_MAX_AGE_MS;
}
