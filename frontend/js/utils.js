/**
 * utils.js — Shared utility functions
 * Hospital Appointment System Frontend
 */

// ── Toast Notifications ──────────────────────────────────────
(function initToasts() {
  const container = document.createElement('div');
  container.className = 'toast-container';
  document.body.appendChild(container);
  window._toastContainer = container;
})();

/**
 * Show a toast notification.
 * @param {string} message
 * @param {'success'|'error'|'info'|'warn'} type
 * @param {number} duration ms
 */
function showToast(message, type = 'info', duration = 3500) {
  const icons = { success: '✓', error: '✕', info: 'ℹ', warn: '⚠' };
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `<span>${icons[type] || 'ℹ'}</span><span>${message}</span>`;
  window._toastContainer.appendChild(toast);

  const remove = () => {
    toast.classList.add('removing');
    toast.addEventListener('animationend', () => toast.remove(), { once: true });
  };
  const timer = setTimeout(remove, duration);
  toast.addEventListener('click', () => { clearTimeout(timer); remove(); });
}

// ── Page Loader ───────────────────────────────────────────────
function showPageLoader() {
  let loader = document.getElementById('page-loader');
  if (!loader) {
    loader = document.createElement('div');
    loader.id = 'page-loader';
    loader.className = 'page-loader';
    loader.innerHTML = `
      <div class="page-loader-inner">
        <div class="page-loader-logo">Med<span>Flow</span></div>
        <div class="spinner"></div>
      </div>`;
    document.body.prepend(loader);
  }
  loader.classList.remove('hidden');
}

function hidePageLoader() {
  const loader = document.getElementById('page-loader');
  if (loader) {
    loader.classList.add('hidden');
    setTimeout(() => loader.remove(), 400);
  }
}

// ── Date / Time Formatting ────────────────────────────────────
/**
 * Format ISO datetime string to human-readable.
 * @param {string} iso
 * @returns {string}
 */
function formatDateTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return d.toLocaleString('en-US', {
    month: 'short', day: 'numeric', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  });
}

function formatDate(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function formatTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
}

/** Convert local datetime-local input value to ISO string */
function localInputToISO(val) {
  if (!val) return null;
  return new Date(val).toISOString();
}

/** Convert ISO to datetime-local input value (YYYY-MM-DDTHH:MM) */
function isoToLocalInput(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  const pad = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

// ── Status Badge HTML ─────────────────────────────────────────
function statusBadge(status) {
  const s = (status || '').toLowerCase();
  return `<span class="badge badge-${s}">${s}</span>`;
}

function roleBadge(role) {
  const r = (role || '').toLowerCase();
  return `<span class="badge badge-${r}">${r}</span>`;
}

// ── Get initials from name ────────────────────────────────────
function getInitials(name) {
  if (!name) return '?';
  const parts = name.trim().split(' ');
  if (parts.length === 1) return parts[0][0].toUpperCase();
  return (parts[0][0] + parts[parts.length-1][0]).toUpperCase();
}

// ── Debounce ──────────────────────────────────────────────────
function debounce(fn, delay = 300) {
  let timer;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

// ── Live clock ────────────────────────────────────────────────
function startClock(elementId) {
  const el = document.getElementById(elementId);
  if (!el) return;
  const update = () => {
    el.textContent = new Date().toLocaleTimeString('en-US', {
      hour: '2-digit', minute: '2-digit', second: '2-digit'
    });
  };
  update();
  setInterval(update, 1000);
}

// ── Mobile Sidebar Toggle ─────────────────────────────────────
function initMobileSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebar-overlay');
  const menuBtn = document.getElementById('topbar-menu-btn');
  if (!sidebar || !overlay || !menuBtn) return;

  menuBtn.addEventListener('click', () => {
    sidebar.classList.toggle('open');
    overlay.classList.toggle('visible');
  });
  overlay.addEventListener('click', () => {
    sidebar.classList.remove('open');
    overlay.classList.remove('visible');
  });
}

// ── Confirm Modal ─────────────────────────────────────────────
function confirmDialog(title, message, onConfirm) {
  let overlay = document.getElementById('confirm-overlay');
  if (!overlay) {
    overlay = document.createElement('div');
    overlay.id = 'confirm-overlay';
    overlay.className = 'modal-overlay confirm-dialog';
    overlay.innerHTML = `
      <div class="modal" style="max-width:420px">
        <div style="text-align:center;padding:8px 0 4px">
          <div class="confirm-icon">⚠️</div>
          <div style="font-family:var(--font-display);font-size:17px;font-weight:700;color:var(--text-primary);margin-bottom:10px" id="confirm-title"></div>
          <div class="confirm-msg" id="confirm-msg"></div>
        </div>
        <div class="modal-footer" style="justify-content:center;gap:10px;margin-top:20px;padding-top:16px;border-top:1px solid var(--border-subtle)">
          <button class="btn btn-secondary" id="confirm-cancel">Cancel</button>
          <button class="btn btn-danger" id="confirm-ok">Delete</button>
        </div>
      </div>`;
    document.body.appendChild(overlay);
  }
  document.getElementById('confirm-title').textContent = title;
  document.getElementById('confirm-msg').textContent = message;
  overlay.classList.add('open');

  const cancel = document.getElementById('confirm-cancel');
  const ok = document.getElementById('confirm-ok');

  const close = () => overlay.classList.remove('open');

  const newOk = ok.cloneNode(true);
  ok.parentNode.replaceChild(newOk, ok);
  const newCancel = cancel.cloneNode(true);
  cancel.parentNode.replaceChild(newCancel, cancel);

  document.getElementById('confirm-cancel').addEventListener('click', close);
  document.getElementById('confirm-ok').addEventListener('click', () => {
    close();
    onConfirm();
  });
}

// ── Empty state row for tables ────────────────────────────────
function emptyTableRow(colSpan, message = 'No records found') {
  return `<tr><td colspan="${colSpan}" style="padding:40px;text-align:center;color:var(--text-muted);font-size:13px">
    <div style="font-size:28px;margin-bottom:10px;opacity:0.4">📋</div>
    <div style="font-weight:600;color:var(--text-secondary);margin-bottom:4px">${message}</div>
  </td></tr>`;
}

function loadingTableRow(colSpan) {
  return `<tr class="loading-row"><td colspan="${colSpan}">
    <div class="spinner"></div>
    <div>Loading...</div>
  </td></tr>`;
}

// ── Set active nav item ───────────────────────────────────────
function setActiveNav(id) {
  document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
  const el = document.getElementById(id);
  if (el) el.classList.add('active');
}

// ── Switch dashboard view ─────────────────────────────────────
function showView(id, navId) {
  document.querySelectorAll('.view-section').forEach(el => el.classList.remove('active'));
  const view = document.getElementById(id);
  if (view) view.classList.add('active');
  if (navId) setActiveNav(navId);

  // Update topbar title
  const titleEl = document.querySelector('.topbar-page-title');
  if (titleEl) {
    const navEl = document.getElementById(navId);
    if (navEl) {
      const text = navEl.querySelector('span:last-child');
      if (text) titleEl.textContent = text.textContent;
    }
  }
}
