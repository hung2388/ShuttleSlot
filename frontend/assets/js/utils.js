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
  };
  const [cls, label] = map[status] || ['bg-secondary', status || 'N/A'];
  return `<span class="badge ${cls}">${label}</span>`;
}

export function showToast(message, type = 'success') {
  let container = document.getElementById('ss-toast-container');
  if (!container) {
    container = document.createElement('div');
    container.id = 'ss-toast-container';
    container.className = 'toast-container position-fixed top-0 end-0 p-3';
    container.style.zIndex = '1100';
    document.body.appendChild(container);
  }
  const bg = type === 'danger' ? 'text-bg-danger' : type === 'warning' ? 'text-bg-warning' : 'text-bg-success';
  const el = document.createElement('div');
  el.className = `toast align-items-center ${bg} border-0`;
  el.role = 'alert';
  el.innerHTML = `
    <div class="d-flex">
      <div class="toast-body">${message}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
    </div>`;
  container.appendChild(el);
  const t = new bootstrap.Toast(el, { delay: 4000 });
  t.show();
  el.addEventListener('hidden.bs.toast', () => el.remove());
}
