const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

/**
 * Fetch published job opportunities for the Careers page.
 * Returns an empty list when the backend has no published job posts.
 */
export async function fetchJobs(signal) {
  const res = await fetch(`${API_BASE}/api/jobs/`, {
    signal,
    cache: 'no-store',
  });

  if (!res.ok) throw new Error(`Jobs API responded with ${res.status}`);

  const payload = await res.json();
  if (Array.isArray(payload?.results)) return payload.results;
  return Array.isArray(payload) ? payload : [];
}
