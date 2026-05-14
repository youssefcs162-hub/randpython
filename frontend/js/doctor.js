/**
 * doctor.js — Doctor Dashboard
 * Doctors see only their own appointments, can update status.
 */

let doctorProfile = null;
let myAppointments = [];
let filteredDoctorAppts = [];

async function initDoctorDashboard() {
  if (!Auth.requireRole('doctor')) return;

  const user = Auth.getUser();
  populateDoctorUI(user);
  startClock('topbar-clock');
  initMobileSidebar();

  document.getElementById('logout-btn')?.addEventListener('click', () => Auth.logout());
  document.getElementById('logout-btn-2')?.addEventListener('click', () => Auth.logout());

  // Nav
  document.querySelectorAll('.nav-item[data-view]').forEach(item => {
    item.addEventListener('click', () => {
      showView(item.dataset.view, item.id);
      loadDoctorViewData(item.dataset.view);
    });
  });

  // Filters
  document.getElementById('appt-search')?.addEventListener('input', debounce(filterDoctorAppts, 300));
  document.getElementById('appt-filter-status')?.addEventListener('change', filterDoctorAppts);

  showView('view-overview', 'nav-overview');
  await loadDoctorData();
}

function populateDoctorUI(user) {
  const initials = getInitials(user?.name || 'Dr');
  document.querySelectorAll('.user-initials').forEach(el => el.textContent = initials);
  document.querySelectorAll('.user-display-name').forEach(el => el.textContent = user?.name || 'Doctor');
  document.querySelectorAll('.user-display-role').forEach(el => el.textContent = 'Doctor');
  document.querySelectorAll('.topbar-avatar').forEach(el => el.textContent = initials);
  document.querySelectorAll('.profile-name-display').forEach(el => el.textContent = 'Dr. ' + (user?.name || ''));
  document.querySelectorAll('.profile-email-display').forEach(el => el.textContent = user?.email || '');
}

async function loadDoctorData() {
  await Promise.all([loadDoctorProfile(), loadMyAppointments()]);
}

async function loadDoctorViewData(view) {
  if (view === 'view-overview') await loadDoctorData();
  else if (view === 'view-appointments') await loadMyAppointments();
  else if (view === 'view-profile') await loadDoctorProfile();
}

async function loadDoctorProfile() {
  try {
    const doctors = await doctorsApi.list();
    const user = Auth.getUser();
    doctorProfile = doctors.find(d => d.user_id === user.id);
    if (doctorProfile) {
      document.querySelectorAll('.doctor-specialization').forEach(el => {
        el.textContent = doctorProfile.specialization || 'General';
      });
      setEl('profile-specialization', doctorProfile.specialization || '—');
      setEl('profile-doctor-id', `#${doctorProfile.id}`);
    }
  } catch (err) { /* non-critical */ }
}

async function loadMyAppointments() {
  const tbody = document.getElementById('appointments-tbody');
  if (!tbody) return;
  tbody.innerHTML = loadingTableRow(6);
  try {
    myAppointments = await appointmentsApi.list();
    filteredDoctorAppts = [...myAppointments];
    renderDoctorApptsTable(filteredDoctorAppts);
    updateDoctorOverviewStats();
  } catch (err) {
    tbody.innerHTML = emptyTableRow(6, 'Failed to load appointments');
    showToast(err.message, 'error');
  }
}

function updateDoctorOverviewStats() {
  const total = myAppointments.length;
  const upcoming = myAppointments.filter(a => a.status === 'scheduled' && new Date(a.datetime) >= new Date()).length;
  const completed = myAppointments.filter(a => a.status === 'completed').length;
  const today = myAppointments.filter(a => {
    const d = new Date(a.datetime);
    const now = new Date();
    return d.toDateString() === now.toDateString() && a.status === 'scheduled';
  }).length;

  setEl('stat-total', total);
  setEl('stat-upcoming', upcoming);
  setEl('stat-completed', completed);
  setEl('stat-today', today);

  // Next appointment
  const next = myAppointments
    .filter(a => a.status === 'scheduled' && new Date(a.datetime) >= new Date())
    .sort((a, b) => new Date(a.datetime) - new Date(b.datetime))[0];

  const nextEl = document.getElementById('next-appointment-info');
  if (nextEl) {
    nextEl.textContent = next ? formatDateTime(next.datetime) : 'No upcoming appointments';
  }

  // Overview table
  renderOverviewAppts();
}

function renderOverviewAppts() {
  const tbody = document.getElementById('overview-appts-tbody');
  if (!tbody) return;
  const upcoming = myAppointments
    .filter(a => a.status === 'scheduled')
    .sort((a, b) => new Date(a.datetime) - new Date(b.datetime))
    .slice(0, 5);

  if (!upcoming.length) { tbody.innerHTML = emptyTableRow(4, 'No upcoming appointments'); return; }
  tbody.innerHTML = upcoming.map(a => `
    <tr>
      <td class="primary">#${a.id}</td>
      <td>Patient #${a.patient_id}</td>
      <td>${formatDateTime(a.datetime)}</td>
      <td>${statusBadge(a.status)}</td>
    </tr>`).join('');
}

function renderDoctorApptsTable(appts) {
  const tbody = document.getElementById('appointments-tbody');
  if (!tbody) return;
  setEl('appt-count', appts.length);
  if (!appts.length) { tbody.innerHTML = emptyTableRow(6, 'No appointments found'); return; }

  tbody.innerHTML = appts.map(a => `
    <tr>
      <td class="primary" style="font-family:var(--font-mono)">#${a.id}</td>
      <td>Patient #${a.patient_id}</td>
      <td>${formatDateTime(a.datetime)}</td>
      <td>${statusBadge(a.status)}</td>
      <td>
        ${a.status === 'scheduled' ? `
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            <button class="btn btn-sm btn-secondary" onclick="markCompleted(${a.id})" title="Mark as Completed">✓ Complete</button>
            <button class="btn btn-sm btn-danger" onclick="markCancelled(${a.id})" title="Cancel">✕ Cancel</button>
          </div>` : `<span style="color:var(--text-muted);font-size:12px">No actions</span>`
        }
      </td>
    </tr>`).join('');
}

function filterDoctorAppts() {
  const search = (document.getElementById('appt-search')?.value || '').toLowerCase();
  const status = document.getElementById('appt-filter-status')?.value || '';
  filteredDoctorAppts = myAppointments.filter(a => {
    const matchSearch = !search || String(a.id).includes(search) || String(a.patient_id).includes(search);
    const matchStatus = !status || a.status === status;
    return matchSearch && matchStatus;
  });
  renderDoctorApptsTable(filteredDoctorAppts);
}

async function markCompleted(id) {
  try {
    await appointmentsApi.updateStatus(id, 'completed');
    showToast('Appointment marked as completed', 'success');
    await loadMyAppointments();
  } catch (err) { showToast(err.message, 'error'); }
}

async function markCancelled(id) {
  try {
    await appointmentsApi.updateStatus(id, 'cancelled');
    showToast('Appointment cancelled', 'warn');
    await loadMyAppointments();
  } catch (err) { showToast(err.message, 'error'); }
}

function setEl(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val;
}
