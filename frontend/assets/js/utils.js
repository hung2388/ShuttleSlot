export function escapeHtml(str) {
  return String(str ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

export function formatDateTimeVN(val) {
  if (!val) return '—';
  const d = new Date(val);
  if (Number.isNaN(d.getTime())) return String(val);
  return d.toLocaleString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function formatDateVN(val) {
  if (!val) return '—';
  const parts = String(val).slice(0, 10).split('-');
  if (parts.length === 3) return `${parts[2]}/${parts[1]}/${parts[0]}`;
  return String(val);
}

export function formatVND(amount) {
  const n = Number(amount || 0);
  return n.toLocaleString('vi-VN') + 'đ';
}

export function todayISO(offsetDays = 0) {
  const d = new Date();
  d.setDate(d.getDate() + offsetDays);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

export function statusBadge(status) {
  const map = {
    PendingPayment: ['bg-warning text-dark', 'Chờ thanh toán'],
    Confirmed: ['bg-success', 'Đã xác nhận'],
    CheckedIn: ['bg-primary', 'Đang chơi'],
    Completed: ['bg-secondary', 'Hoàn tất'],
    Cancelled: ['bg-danger', 'Đã hủy'],
    Expired: ['bg-dark', 'Hết hạn'],
    Paid: ['bg-success', 'Đã thanh toán'],
    PartiallyPaid: ['bg-warning text-dark', 'Thanh toán một phần'],
    Unpaid: ['bg-danger', 'Chưa thanh toán'],
    Refunded: ['bg-info text-dark', 'Đã hoàn tiền'],
    Active: ['bg-success', 'Hoạt động'],
    PendingConflict: ['bg-warning text-dark', 'Chờ xử lý trùng lịch'],
    TopUp: ['bg-success-subtle text-success border border-success-subtle', 'Nạp ví'],
    Payment: ['bg-danger-subtle text-danger border border-danger-subtle', 'Thanh toán'],
    Refund: ['bg-info-subtle text-info-emphasis border border-info-subtle', 'Hoàn tiền'],
    Adjustment: ['bg-warning-subtle text-warning-emphasis border border-warning-subtle', 'Điều chỉnh'],
  };
  const [cls, label] = map[status] || ['bg-secondary', escapeHtml(status || 'N/A')];
  return `<span class="badge ${cls}">${label}</span>`;
}

export function showToast(message, type = 'success') {
  if (type === 'danger') {
    showErrorModal(message);
    return;
  }
  let container = document.getElementById('ss-toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'ss-toast-container';
    container.className = 'toast-container position-fixed top-0 end-0 p-3';
    container.style.zIndex = '1100';
    document.body.appendChild(container);
  }
  const bg = type === 'warning' ? 'text-bg-warning' : 'text-bg-success';
  const el = document.createElement('div');
  el.className = `toast align-items-center ${bg} border-0`;
  el.role = 'alert';
  el.innerHTML = `
    <div class="d-flex">
      <div class="toast-body fw-semibold">${escapeHtml(message || 'Thao tác hoàn tất.')}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
    </div>`;
  container.appendChild(el);
  const t = new bootstrap.Toast(el, { delay: 3800 });
  t.show();
  el.addEventListener('hidden.bs.toast', () => el.remove());
}

/**
 * Center Error Panel Modal (UX v2 Q3.1 = C):
 * Displays impossible-to-miss centered error modal with field-level list & technical SQL/HTTP details.
 */
export function showErrorModal(errOrMessage, opts = {}) {
  const isErrObj = errOrMessage && typeof errOrMessage === 'object';
  const message = isErrObj ? (errOrMessage.message || 'Đã xảy ra lỗi không xác định.') : (String(errOrMessage || 'Đã xảy ra lỗi.'));
  const errorCode = isErrObj ? (errOrMessage.errorCode || `HTTP_${errOrMessage.status || 'ERR'}`) : 'ERROR';
  const fieldErrors = isErrObj && Array.isArray(errOrMessage.fieldErrors) ? errOrMessage.fieldErrors : [];
  const rawDetail = isErrObj ? (errOrMessage.rawDetail || '') : '';
  const title = opts.title || 'Không thể thực hiện thao tác';

  let modalEl = document.getElementById('ss-center-error-modal');
  if (!modalEl) {
    modalEl = document.createElement('div');
    modalEl.id = 'ss-center-error-modal';
    modalEl.className = 'modal fade';
    modalEl.tabIndex = -1;
    modalEl.style.zIndex = '1200';
    modalEl.innerHTML = `
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content border-danger border-2 shadow-lg">
          <div class="modal-header bg-danger text-white py-2">
            <h5 class="modal-title fw-bold d-flex align-items-center gap-2">
              <i class="bi bi-exclamation-octagon-fill fs-4"></i>
              <span id="ss-err-title"></span>
            </h5>
            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
          </div>
          <div class="modal-body">
            <p class="fw-semibold mb-2" id="ss-err-msg"></p>
            <ul class="small text-danger mb-2 d-none" id="ss-err-fields"></ul>
            <details class="small text-muted bg-light p-2 rounded border" id="ss-err-tech-wrap">
              <summary class="fw-semibold" style="cursor:pointer">Chi tiết mã lỗi kỹ thuật (<span class="font-mono" id="ss-err-code"></span>)</summary>
              <div class="font-mono mt-1 text-break" id="ss-err-raw"></div>
            </details>
          </div>
          <div class="modal-footer py-2">
            <button type="button" class="btn btn-outline-danger btn-sm d-none" id="ss-err-reload-btn"><i class="bi bi-arrow-clockwise"></i> Tải lại dữ liệu</button>
            <button type="button" class="btn btn-danger btn-sm px-4 fw-semibold" data-bs-dismiss="modal">Đã hiểu</button>
          </div>
        </div>
      </div>`;
    document.body.appendChild(modalEl);
  }

  modalEl.querySelector('#ss-err-title').textContent = title;
  modalEl.querySelector('#ss-err-msg').textContent = message;
  modalEl.querySelector('#ss-err-code').textContent = errorCode;
  modalEl.querySelector('#ss-err-raw').textContent = rawDetail || `Code: ${errorCode}`;

  const fieldsUl = modalEl.querySelector('#ss-err-fields');
  if (fieldErrors.length) {
    fieldsUl.innerHTML = fieldErrors.map(f => `<li>${escapeHtml(f)}</li>`).join('');
    fieldsUl.classList.remove('d-none');
  } else {
    fieldsUl.classList.add('d-none');
  }

  if (!modalEl.dataset.boundHidden) {
    modalEl.dataset.boundHidden = '1';
    modalEl.addEventListener('hidden.bs.modal', () => {
      if (document.querySelector('.modal.show')) {
        document.body.classList.add('modal-open');
      }
    });
  }

  const reloadBtn = modalEl.querySelector('#ss-err-reload-btn');
  if (typeof opts.onReload === 'function') {
    reloadBtn.classList.remove('d-none');
    reloadBtn.onclick = () => {
      bootstrap.Modal.getOrCreateInstance(modalEl).hide();
      opts.onReload();
    };
  } else {
    reloadBtn.classList.add('d-none');
  }

  bootstrap.Modal.getOrCreateInstance(modalEl).show();
}
