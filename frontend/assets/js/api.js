const FIELD_LABELS = {
  guest_phone: 'Phone number',
  phone: 'Phone number',
  guest_name: 'Full name',
  full_name: 'Full name',
  email: 'Email',
  password: 'Password',
  new_password: 'New password',
  username: 'Username',
  slots: 'Selected time slots',
  voucher_code: 'Voucher code',
  price_per_slot: 'Price per slot',
  reason: 'Reason',
  amount: 'Amount',
  branch_id: 'Branch',
  booking_id: 'Booking ID',
  rating: 'Rating',
  comment: 'Comment',
  play_date: 'Play date',
  start_date: 'Start date',
  end_date: 'End date',
  days_of_week_csv: 'Days of week',
};

export function getToken() {
  return localStorage.getItem('ss_token');
}

function stringifyDetail(val) {
  if (val === null || val === undefined) return '';
  if (typeof val === 'string') return val;
  try {
    return JSON.stringify(val);
  } catch {
    return String(val);
  }
}

function parseErrorDetail(detail, status) {
  if (Array.isArray(detail)) {
    const items = detail.map(d => {
      const loc = Array.isArray(d.loc) ? d.loc.filter(x => x !== 'body').join('.') : '';
      const label = FIELD_LABELS[loc] || loc || 'Input';
      const msg = typeof d.msg === 'string' ? d.msg : stringifyDetail(d.msg);
      return `${label}: ${msg}`;
    });
    return {
      message: 'Invalid input. Please check the highlighted fields below:',
      errorCode: `VALIDATION_${status}`,
      fieldErrors: items,
      rawDetail: stringifyDetail(detail),
    };
  }
  if (detail && typeof detail === 'object') {
    const msg = typeof detail.message === 'string' && detail.message.trim()
      ? detail.message
      : (typeof detail.error_code === 'string' ? detail.error_code : `Server error (HTTP ${status})`);
    return {
      message: msg,
      errorCode: typeof detail.error_code === 'string' ? detail.error_code : `HTTP_${status}`,
      fieldErrors: [],
      rawDetail: stringifyDetail(detail.detail),
    };
  }
  return {
    message: typeof detail === 'string' && detail.trim() ? detail : `Request failed (HTTP ${status}).`,
    errorCode: `HTTP_${status}`,
    fieldErrors: [],
    rawDetail: '',
  };
}

export async function apiFetch(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  const token = getToken();
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  let res;
  try {
    res = await fetch(path, { ...options, headers });
  } catch (netErr) {
    const err = new Error('Unable to connect to the ShuttleSlot server (check that uvicorn is running on port 8000).');
    err.status = 0;
    err.errorCode = 'NETWORK_ERROR';
    err.fieldErrors = [];
    err.rawDetail = String(netErr);
    throw err;
  }

  let payload = null;
  try {
    payload = await res.json();
  } catch {
    payload = null;
  }

  if (!res.ok) {
    const parsed = parseErrorDetail(payload?.detail, res.status);
    const err = new Error(parsed.message);
    err.status = res.status;
    err.errorCode = parsed.errorCode;
    err.fieldErrors = parsed.fieldErrors;
    err.rawDetail = parsed.rawDetail;
    err.payload = payload;
    throw err;
  }
  return payload;
}
