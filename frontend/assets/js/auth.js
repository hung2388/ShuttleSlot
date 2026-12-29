import { apiFetch } from './api.js';
import { escapeHtml } from './utils.js';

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
  if (user?.role === 'Customer') {
    roleLinks = `<li class="nav-item"><a class="nav-link text-nowrap ${activePath === 'profile' ? 'active fw-bold' : ''}" href="/profile.html"><i class="bi bi-person-badge"></i> Profile &amp; Wallet</a></li>`;
  } else if (user?.role === 'Staff') {
    roleLinks = `<li class="nav-item"><a class="nav-link text-nowrap ${activePath === 'staff' ? 'active fw-bold' : ''}" href="/staff.html"><i class="bi bi-shop"></i> Counter POS</a></li>`;
  } else if (user?.role === 'Manager') {
    roleLinks = `
      <li class="nav-item"><a class="nav-link text-nowrap ${activePath === 'staff' ? 'active fw-bold' : ''}" href="/staff.html"><i class="bi bi-shop"></i> Counter POS</a></li>
      <li class="nav-item"><a class="nav-link text-nowrap ${activePath === 'manager' ? 'active fw-bold' : ''}" href="/manager.html"><i class="bi bi-graph-up-arrow"></i> Manager</a></li>`;
  } else if (user?.role === 'Admin') {
    roleLinks = `<li class="nav-item"><a class="nav-link text-nowrap ${activePath === 'admin' ? 'active fw-bold' : ''}" href="/admin.html"><i class="bi bi-shield-lock"></i> Admin &amp; DB Lab</a></li>`;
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
          <div class="small text-muted px-2">Loading notifications...</div>
        </div>
      </li>`;
  }

  const displayName = user ? (user.FullName || user.full_name || user.username || '') : '';
  const safeRole = escapeHtml(user?.role || '');
  const safeDisplayName = escapeHtml(displayName);
  const rightHtml = user
    ? `
      ${notifHtml}
      <li class="nav-item d-flex align-items-center gap-2 flex-nowrap">
        ${user.role === 'Customer'
          ? `<a href="/profile.html" class="badge bg-light text-dark border text-decoration-none text-truncate" style="max-width:210px" title="${safeRole}: ${safeDisplayName}"><i class="bi bi-person-circle text-success me-1"></i>${safeDisplayName}</a>`
          : `<span class="badge bg-light text-dark border text-truncate" style="max-width:210px" title="${safeRole}: ${safeDisplayName}">${safeRole}: ${safeDisplayName}</span>`}
        <button class="btn btn-sm btn-outline-light text-nowrap flex-shrink-0" id="ss-logout-btn">Sign Out</button>
      </li>`
    : `<li class="nav-item"><a class="btn btn-sm btn-emerald text-nowrap" href="/login.html"><i class="bi bi-person-circle"></i> Sign In / Demo</a></li>`;

  navHost.innerHTML = `
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark sticky-top shadow-sm">
      <div class="container-fluid px-3">
        <a class="navbar-brand text-white d-flex align-items-center gap-2" href="/welcome/" title="ShuttleSlot Welcome">
          <img src="/assets/icons/logo-64.png" alt="ShuttleSlot" width="26" height="26" style="border-radius:6px">
          <span>ShuttleSlot</span>
        </a>
        <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#ssNav">
          <span class="navbar-toggler-icon"></span>
        </button>
        <div class="collapse navbar-collapse" id="ssNav">
          <ul class="navbar-nav me-auto mb-2 mb-lg-0 gap-lg-1">
            <li class="nav-item"><a class="nav-link text-nowrap ${activePath === 'index' ? 'active fw-bold' : ''}" href="/index.html"><i class="bi bi-map"></i> Court Map</a></li>
            <li class="nav-item"><a class="nav-link text-nowrap ${activePath === 'booking' ? 'active fw-bold' : ''}" href="/booking.html"><i class="bi bi-calendar-check"></i> Book Court</a></li>
            <li class="nav-item"><a class="nav-link text-nowrap ${activePath === 'pricing' ? 'active fw-bold' : ''}" href="/pricing.html"><i class="bi bi-tags"></i> Pricing</a></li>
            <li class="nav-item"><a class="nav-link text-nowrap ${activePath === 'my-bookings' ? 'active fw-bold' : ''}" href="/my-bookings.html"><i class="bi bi-ticket-perforated"></i> My Bookings</a></li>
            <li class="nav-item"><a class="nav-link text-nowrap ${activePath === 'about' ? 'active fw-bold' : ''}" href="/about.html"><i class="bi bi-info-circle"></i> About</a></li>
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
        list.innerHTML = '<div class="small text-muted p-2">No notifications yet.</div>';
      } else {
        list.innerHTML = data.notifications.map(n => `
          <div class="p-2 border-bottom ${n.IsRead ? '' : 'bg-light'}">
            <div class="fw-semibold small">${escapeHtml(n.Title)}</div>
            <div class="small text-muted">${escapeHtml(n.Message)}</div>
          </div>`).join('');
      }
    } catch { /* ignore */ }
  }
}

export function renderFooter() {
  const host = document.getElementById('ss-footer');
  if (!host) return;
  host.innerHTML = `
    <footer class="ss-footer mt-auto no-print">
      <div class="container py-4">
        <div class="row g-3 align-items-start">
          <div class="col-md-5">
            <div class="fw-bold fs-5 text-white mb-1 d-flex align-items-center gap-2">
              <img src="/assets/icons/logo-64.png" alt="ShuttleSlot" width="24" height="24" style="border-radius:6px">
              <span>ShuttleSlot</span>
            </div>
            <p class="small text-secondary mb-0">Multi-branch badminton court booking &amp; venue operations platform. Real-time transactional integrity powered by Microsoft SQL Server.</p>
          </div>
          <div class="col-6 col-md-3">
            <div class="small fw-semibold text-white mb-2">Explore</div>
            <ul class="list-unstyled small mb-0 d-flex flex-column gap-1">
              <li><a href="/welcome/">Welcome Page</a></li>
              <li><a href="/index.html">Branch Map</a></li>
              <li><a href="/booking.html">Book a Court</a></li>
              <li><a href="/pricing.html">Dynamic Pricing</a></li>
              <li><a href="/about.html">About &amp; Reviews</a></li>
            </ul>
          </div>
          <div class="col-6 col-md-4">
            <div class="small fw-semibold text-white mb-2">Account</div>
            <ul class="list-unstyled small mb-0 d-flex flex-column gap-1">
              <li><a href="/my-bookings.html">Lookup &amp; My Bookings</a></li>
              <li><a href="/profile.html">Profile, Membership &amp; Wallet</a></li>
              <li><a href="/login.html">Sign In / Demo Accounts</a></li>
            </ul>
          </div>
        </div>
        <div class="border-top border-secondary border-opacity-25 mt-3 pt-3 d-flex flex-wrap justify-content-between small text-secondary gap-2">
          <span>© 2026 ShuttleSlot — Badminton Court Booking System</span>
          <span>Cancellation policy: ≥24h 100% refund · 6–24h 50% refund · &lt;6h no refund</span>
        </div>
      </div>
    </footer>`;
}
