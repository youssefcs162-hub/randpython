/**
 * patient.js — Patient Dashboard
 * Patients book appointments, view history, cancel scheduled ones.
 */

let patientProfile = null;
let myPatientAppts = [];
let allPatientDoctors = [];
let filteredPatientAppts = [];

async function initPatientDashboard() {
  if (!Auth.requireRole('patient')) return;

  const user = Auth.getUser();
  populatePatientUI(user);
  startClock('topbar-clock');
  initMobileSidebar();

  document.getElementById('logout-btn')?.addEventListener('click', () => Auth.logout());
  document.getElementById('logout-btn-2')?.addEventListener('click', () => Auth.logout());

  document.querySelectorAll('.nav-item[data-view]').forEach(item => {
    item.addEventListener('click', () => {
      showView(item.dataset.view, item.id);
      loadPatientViewData(item.dataset.view);
    });
  });

  // Book appointment modal
  document.getElementById('book-appt-btn')?.addEventListener('click', openBookModal);
  document.getElementById('book-appt-btn-2')?.addEventListener('click', openBookModal);
  document.getElementById('book-modal-form')?.addEventListener('submit', handleBookAppointment);
  document.getElementById('book-modal-close')?.addEventListener('click', () => closeModal('book-modal'));
  document.getElementById('book-modal-cancel')?.addEventListener('click', () => closeModal('book-modal'));

  // Filters
  document.getElementById('appt-search')?.addEventListener('input', debounce(filterPatientAppts, 300));
  document.getElementById('appt-filter-status')?.addEventListener('change', filterPatientAppts);

  showView('view-overview', 'nav-overview');
  await loadPatientData();
}

function populatePatientUI(user) {
  const initials = getInitials(user?.name || 'P');
  document.querySelectorAll('.user-initials').forEach(el => el.textContent = initials);
  document.querySelectorAll('.user-display-name').forEach(el => el.textContent = user?.name || 'Patient');
  document.querySelectorAll('.user-display-role').forEach(el => el.textContent = 'Patient');
  document.querySelectorAll('.topbar-avatar').forEach(el => el.textContent = initials);
  document.querySelectorAll('.profile-name-display').forEach(el => el.textContent = user?.name || '');
  document.querySelectorAll('.profile-email-display').forEach(el => el.textContent = user?.email || '');
}

async function loadPatientData() {
  await Promise.all([loadPatientProfile(), loadPatientAppointments(), loadDoctorsForBooking()]);
}

async function loadPatientViewData(view) {
  if (view === 'view-overview') await loadPatientData();
  else if (view === 'view-appointments') await loadPatientAppointments();
  else if (view === 'view-book') { await loadDoctorsForBooking(); renderDoctorCards(); }
}

async function loadPatientProfile() {
  try {
    const user = Auth.getUser();
    const patients = await patientsApi.list().catch(() => null);
    if (patients) {
      patientProfile = patients.find(p => p.user_id === user.id);
    }
    if (patientProfile) {
      setEl('profile-age', patientProfile.age || '—');
      setEl('profile-patient-id', `#${patientProfile.id}`);
    }
  } catch { /* non-critical */ }
}

async function loadDoctorsForBooking() {
  try {
    allPatientDoctors = await doctorsApi.list();
    populateDoctorBookingSelect();
  } catch { /* non-critical */ }
}

function populateDoctorBookingSelect() {
  const sel = document.getElementById('book-doctor-id');
  if (!sel) return;
  sel.innerHTML = '<option value="">Select a doctor...</option>' +
    allPatientDoctors.map(d => `<option value="${d.id}">Dr. ${d.user?.name} — ${d.specialization}</option>`).join('');
}

function renderDoctorCards() {
  const grid = document.getElementById('doctors-grid');
  if (!grid) return;
  if (!allPatientDoctors.length) {
    grid.innerHTML = '<p style="color:var(--text-muted)">No doctors available.</p>';
    return;
  }
  grid.innerHTML = allPatientDoctors.map(d => `
    <div style="background:var(--bg-surface);border:1px solid var(--border-subtle);border-radius:var(--radius-lg);padding:18px;display:flex;flex-direction:column;gap:12px;transition:border-color 0.2s" onmouseenter="this.style.borderColor='var(--border-default)'" onmouseleave="this.style.borderColor='var(--border-subtle)'">
      <div style="display:flex;align-items:center;gap:12px">
        <div style="width:44px;height:44px;border-radius:50%;background:linear-gradient(135deg,var(--accent-primary),#0066cc);display:flex;align-items:center;justify-content:center;font-size:15px;font-weight:700;color:var(--bg-void);font-family:var(--font-display)">${getInitials(d.user?.name)}</div>
        <div>
          <div style="font-weight:600;color:var(--text-primary)">Dr. ${d.user?.name || '—'}</div>
          <div style="font-size:12px;color:var(--text-muted)">${d.specialization || 'General'}</div>
        </div>
      </div>
      <button class="btn btn-primary btn-sm" onclick="quickBook(${d.id})">Book Appointment</button>
    </div>`).join('');
}

async function loadPatientAppointments() {
  const tbody = document.getElementById('appointments-tbody');
  if (!tbody) return;
  tbody.innerHTML = loadingTableRow(5);
  try {
    myPatientAppts = await appointmentsApi.list();
    filteredPatientAppts = [...myPatientAppts];
    renderPatientApptsTable(filteredPatientAppts);
    updatePatientOverviewStats();
  } catch (err) {
    tbody.innerHTML = emptyTableRow(5, 'Failed to load appointments');
    showToast(err.message, 'error');
  }
}

function updatePatientOverviewStats() {
  const total = myPatientAppts.length;
  const upcoming = myPatientAppts.filter(a => a.status === 'scheduled' && new Date(a.datetime) >= new Date()).length;
  const completed = myPatientAppts.filter(a => a.status === 'completed').length;
  const cancelled = myPatientAppts.filter(a => a.status === 'cancelled').length;

  setEl('stat-total', total);
  setEl('stat-upcoming', upcoming);
  setEl('stat-completed', completed);
  setEl('stat-cancelled', cancelled);

  // Next appointment
  const next = myPatientAppts
    .filter(a => a.status === 'scheduled' && new Date(a.datetime) >= new Date())
    .sort((a, b) => new Date(a.datetime) - new Date(b.datetime))[0];

  const nextEl = document.getElementById('next-appointment-info');
  if (nextEl) {
    if (next) {
      const doc = allPatientDoctors.find(d => d.id === next.doctor_id);
      nextEl.textContent = `${formatDateTime(next.datetime)}${doc ? ' — Dr. ' + doc.user?.name : ''}`;
    } else {
      nextEl.textContent = 'No upcoming appointments';
    }
  }

  renderPatientOverviewTable();
}

function renderPatientOverviewTable() {
  const tbody = document.getElementById('overview-appts-tbody');
  if (!tbody) return;
  const upcoming = myPatientAppts
    .filter(a => a.status === 'scheduled')
    .sort((a, b) => new Date(a.datetime) - new Date(b.datetime))
    .slice(0, 5);

  if (!upcoming.length) { tbody.innerHTML = emptyTableRow(4, 'No upcoming appointments'); return; }
  tbody.innerHTML = upcoming.map(a => {
    const doc = allPatientDoctors.find(d => d.id === a.doctor_id);
    return `<tr>
      <td class="primary">#${a.id}</td>
      <td>${doc?.user?.name ? 'Dr. ' + doc.user.name : `Doctor #${a.doctor_id}`}</td>
      <td>${formatDateTime(a.datetime)}</td>
      <td>${statusBadge(a.status)}</td>
    </tr>`;
  }).join('');
}

function renderPatientApptsTable(appts) {
  const tbody = document.getElementById('appointments-tbody');
  if (!tbody) return;
  setEl('appt-count', appts.length);
  if (!appts.length) { tbody.innerHTML = emptyTableRow(5, 'No appointments found'); return; }

  tbody.innerHTML = appts.map(a => {
    const doc = allPatientDoctors.find(d => d.id === a.doctor_id);
    return `<tr>
      <td class="primary" style="font-family:var(--font-mono)">#${a.id}</td>
      <td>${doc?.user?.name ? 'Dr. ' + doc.user.name : `Doctor #${a.doctor_id}`}</td>
      <td>${doc?.specialization || '—'}</td>
      <td>${formatDateTime(a.datetime)}</td>
      <td>${statusBadge(a.status)}</td>
      <td>
        ${a.status === 'scheduled' ? `<button class="btn btn-sm btn-danger" onclick="cancelAppointment(${a.id})">Cancel</button>` : `<span style="color:var(--text-muted);font-size:12px">—</span>`}
      </td>
    </tr>`;
  }).join('');
}

function filterPatientAppts() {
  const search = (document.getElementById('appt-search')?.value || '').toLowerCase();
  const status = document.getElementById('appt-filter-status')?.value || '';
  filteredPatientAppts = myPatientAppts.filter(a => {
    const doc = allPatientDoctors.find(d => d.id === a.doctor_id);
    const matchSearch = !search
      || String(a.id).includes(search)
      || (doc?.user?.name || '').toLowerCase().includes(search);
    const matchStatus = !status || a.status === status;
    return matchSearch && matchStatus;
  });
  renderPatientApptsTable(filteredPatientAppts);
}

// ── Book Appointment ──────────────────────────────────────────
function openBookModal() {
  if (!patientProfile) {
    showToast('You need a patient profile to book appointments. Please contact admin.', 'warn');
    return;
  }
  document.getElementById('book-modal-form')?.reset();
  populateDoctorBookingSelect();
  openModal('book-modal');
}

function quickBook(doctorId) {
  if (!patientProfile) {
    showToast('You need a patient profile to book appointments.', 'warn');
    return;
  }
  openModal('book-modal');
  setTimeout(() => {
    document.getElementById('book-doctor-id').value = doctorId;
  }, 50);
}

async function handleBookAppointment(e) {
  e.preventDefault();
  if (!patientProfile) { showToast('No patient profile found.', 'error'); return; }

  const doctor_id = parseInt(document.getElementById('book-doctor-id').value);
  const datetime = localInputToISO(document.getElementById('book-datetime').value);
  const btn = document.getElementById('book-modal-submit');

  if (!doctor_id || !datetime) {
    showToast('Please select a doctor and date/time', 'warn');
    return;
  }

  const selected = new Date(datetime);
  if (selected <= new Date()) {
    showToast('Please select a future date and time', 'warn');
    return;
  }

  btn.disabled = true;
  btn.textContent = 'Booking...';

  try {
    await appointmentsApi.create({ doctor_id, patient_id: patientProfile.id, datetime });
    showToast('Appointment booked successfully!', 'success');
    closeModal('book-modal');
    await loadPatientAppointments();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Confirm Booking';
  }
}

async function cancelAppointment(id) {
  confirmDialog(
    'Cancel Appointment',
    `Cancel appointment #${id}? This cannot be undone.`,
    async () => {
      try {
        await appointmentsApi.cancel(id);
        showToast('Appointment cancelled', 'warn');
        await loadPatientAppointments();
      } catch (err) { showToast(err.message, 'error'); }
    }
  );
}

// ── Helpers ───────────────────────────────────────────────────
function openModal(id) { document.getElementById(id + '-overlay')?.classList.add('open'); }
function closeModal(id) { document.getElementById(id + '-overlay')?.classList.remove('open'); }
document.addEventListener('click', (e) => {
  if (e.target.classList.contains('modal-overlay')) e.target.classList.remove('open');
});

function setEl(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val;
}
