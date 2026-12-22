const FIELD_LABELS = {
  guest_phone: 'Số điện thoại',
  phone: 'Số điện thoại',
  guest_name: 'Họ và tên',
  full_name: 'Họ và tên',
  email: 'Email',
  password: 'Mật khẩu',
  new_password: 'Mật khẩu mới',
  username: 'Tên đăng nhập',
  slots: 'Khung giờ đặt sân',
  voucher_code: 'Mã giảm giá',
  price_per_slot: 'Giá mỗi slot',
  reason: 'Lý do',
  amount: 'Số tiền',
  branch_id: 'Chi nhánh',
  booking_id: 'Mã đơn đặt sân',
  rating: 'Số sao đánh giá',
  comment: 'Nhận xét',
  play_date: 'Ngày chơi',
  start_date: 'Từ ngày',
  end_date: 'Đến ngày',
  days_of_week_csv: 'Thứ trong tuần',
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
      const label = FIELD_LABELS[loc] || loc || 'Dữ liệu';
      const msg = typeof d.msg === 'string' ? d.msg : stringifyDetail(d.msg);
      return `${label}: ${msg}`;
    });
    return {
      message: 'Dữ liệu nhập chưa hợp lệ. Vui lòng kiểm tra lại các trường bên dưới:',
      errorCode: `VALIDATION_${status}`,
      fieldErrors: items,
      rawDetail: stringifyDetail(detail),
    };
  }
  if (detail && typeof detail === 'object') {
    const msg = typeof detail.message === 'string' && detail.message.trim()
      ? detail.message
      : (typeof detail.error_code === 'string' ? detail.error_code : `Lỗi hệ thống (HTTP ${status})`);
    return {
      message: msg,
      errorCode: typeof detail.error_code === 'string' ? detail.error_code : `HTTP_${status}`,
      fieldErrors: [],
      rawDetail: stringifyDetail(detail.detail),
    };
  }
  return {
    message: typeof detail === 'string' && detail.trim() ? detail : `Yêu cầu thất bại (HTTP ${status}).`,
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
    const err = new Error('Không thể kết nối tới máy chủ ShuttleSlot (kiểm tra uvicorn đang chạy tại cổng 8000).');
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
