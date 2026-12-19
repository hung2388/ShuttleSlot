export function getToken() {
  return localStorage.getItem('ss_token');
}

export async function apiFetch(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  const token = getToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(path, { ...options, headers });
  let payload = null;
  try {
    payload = await res.json();
  } catch {
    payload = null;
  }

  if (!res.ok) {
    const detail = payload?.detail;
    const msg = typeof detail === 'object' ? (detail.message || detail.error_code) : (detail || `HTTP ${res.status}`);
    const err = new Error(msg);
    err.status = res.status;
    err.errorCode = typeof detail === 'object' ? detail.error_code : null;
    err.payload = payload;
    throw err;
  }
  return payload;
}
