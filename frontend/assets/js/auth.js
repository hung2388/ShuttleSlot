import { apiFetch } from './api.js';

export function getUser() {
  try {
    return JSON.parse(localStorage.getItem('ss_user') || 'null');
  } catch {
    return null;
  }
}

export function saveAuth(token, user) {
  localStorage.setItem('ss_token', token);
  localStorage.setItem('ss_user', JSON.stringify(user));
}

export function logout() {
  localStorage.removeItem('ss_token');
  localStorage.removeItem('ss_user');
  window.location.href = '/login.html';
}

export function requireRolePage(allowedRoles) {
  const u = getUser();
  if (!u || !allowedRoles.includes(u.role)) {
    window.location.href = '/login.html';
    return null;
  }
  return u;
}

export async function renderNavbar(activePath = '') {
  const navHost = document.getElementById('ss-navbar');
  if (!navHost) return;
  const user = getUser();

  let roleLinks = '';
  if (user?.role === 'Staff') {
    roleLinks = `<li class="nav-item"><a class="nav-link ${activePath === 'staff' ? 'active fw-bold' : ''}" href="/staff.html"><i class="bi bi-shop"></i> Quầy POS</a></li>`;
  } else if (user?.role === 'Manager') {
    roleLinks = `
      <li class="nav-item"><a class="nav-link ${activePath === 'staff' ? 'active fw-bold' : ''}" href="/staff.html"><i class="bi bi-shop"></i> Quầy POS</a></li>
      <li class="nav-item"><a class="nav-link ${activePath === 'manager' ? 'active fw-bold' : ''}" href="/manager.html"><i class="bi bi-graph-up-arrow"></i> Quản lý</a></li>`;
  } else if (user?.role === 'Admin') {
    roleLinks = `<li class="nav-item"><a class="nav-link ${activePath === 'admin' ? 'active fw-bold' : ''}" href="/admin.html"><i class="bi bi-shield-lock"></i> Admin & DB Lab</a></li>`;
  }

  let notifHtml = '';
  if (user?.role === 'Customer') {
    notifHtml = `
      <li class="nav-item dropdown me-2">
        <a class="nav-link position-relative" href="#" id="ss-notif-btn" data-bs-toggle="dropdown">
          <i class="bi bi-bell fs-5"></i>
          <span class="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger d-none" id="ss-notif-badge">0</span>
        </a>
        <div class="dropdown-menu dropdown-menu-end p-2" style="width:320px;max-height:360px;overflow-y:auto" id="ss-notif-list">
          <div class="small text-muted px-2">Đang tải thông báo...</div>
        </div>
      </li>`;
  }

  const rightHtml = user
    ? `
      ${notifHtml}
      <li class="nav-item d-flex align-items-center gap-2">
        <span class="badge bg-light text-dark border">${user.role}: ${user.FullName || user.full_name || user.username}</span>
        <button class="btn btn-sm btn-outline-light" id="ss-logout-btn">Đăng xuất</button>
      </li>`
    : `<li class="nav-item"><a class="btn btn-sm btn-emerald" href="/login.html"><i class="bi bi-person-circle"></i> Đăng nhập / Demo</a></li>`;

  navHost.innerHTML = `
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark sticky-top shadow-sm">
      <div class="container-fluid px-3">
        <a class="navbar-brand text-white" href="/index.html">
          <i class="bi bi-trophy-fill text-success me-1"></i> ShuttleSlot
        </a>
        <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#ssNav">
          <span class="navbar-toggler-icon"></span>
        </button>
        <div class="collapse navbar-collapse" id="ssNav">
          <ul class="navbar-nav me-auto mb-2 mb-lg-0">
            <li class="nav-item"><a class="nav-link ${activePath === 'index' ? 'active fw-bold' : ''}" href="/index.html"><i class="bi bi-map"></i> Bản đồ sân</a></li>
            <li class="nav-item"><a class="nav-link ${activePath === 'booking' ? 'active fw-bold' : ''}" href="/booking.html"><i class="bi bi-calendar-check"></i> Đặt sân</a></li>
            <li class="nav-item"><a class="nav-link ${activePath === 'my-bookings' ? 'active fw-bold' : ''}" href="/my-bookings.html"><i class="bi bi-ticket-perforated"></i> Tra cứu / Lịch đặt</a></li>
            ${roleLinks}
          </ul>
          <ul class="navbar-nav align-items-center">${rightHtml}</ul>
        </div>
      </div>
    </nav>`;

  const logoutBtn = document.getElementById('ss-logout-btn');
  if (logoutBtn) logoutBtn.addEventListener('click', logout);

  if (user?.role === 'Customer') {
    try {
      const data = await apiFetch('/api/me/notifications');
      const badge = document.getElementById('ss-notif-badge');
      const list = document.getElementById('ss-notif-list');
      if (data.unread_count > 0) {
        badge.textContent = data.unread_count;
        badge.classList.remove('d-none');
      }
      if (!data.notifications.length) {
        list.innerHTML = '<div class="small text-muted p-2">Chưa có thông báo nào.</div>';
      } else {
        list.innerHTML = data.notifications.map(n => `
          <div class="p-2 border-bottom ${n.IsRead ? '' : 'bg-light'}">
            <div class="fw-semibold small">${n.Title}</div>
            <div class="small text-muted">${n.Message}</div>
          </div>`).join('');
      }
    } catch { /* ignore */ }
  }
}
