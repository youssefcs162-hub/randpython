/**
 * api.js — Centralized API Client
 * Handles all HTTP requests with automatic JWT attachment,
 * 401 auto-logout, and error normalization.
 */

const API_BASE = '/api/v1';

// ── Token & Session Helpers ───────────────────────────────────
const Auth = {
  getToken() { return localStorage.getItem('access_token'); },
  setToken(t) { localStorage.setItem('access_token', t); },

  getUser() {
    try { return JSON.parse(localStorage.getItem('user_info') || 'null'); }
    catch { return null; }
  },
  setUser(u) { localStorage.setItem('user_info', JSON.stringify(u)); },

  getRole() { return localStorage.getItem('user_role'); },
  setRole(r) { localStorage.setItem('user_role', r); },

  save({ access_token, user }) {
    this.setToken(access_token);
    this.setUser(user);
    this.setRole(user.role);
  },

  clear() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('user_info');
    localStorage.removeItem('user_role');
  },

  isLoggedIn() { return !!this.getToken(); },

  /** Redirect to login if not authenticated */
  requireAuth() {
    if (!this.isLoggedIn()) {
      window.location.href = '/login';
      return false;
    }
    return true;
  },

  /** Require a specific role, redirect otherwise */
  requireRole(...roles) {
    if (!this.requireAuth()) return false;
    const role = this.getRole();
    if (!roles.includes(role)) {
      // Wrong role — redirect to their own dashboard
      this.redirectByRole(role);
      return false;
    }
    return true;
  },

  redirectByRole(role) {
    const map = { admin: '/admin', doctor: '/doctor', patient: '/patient' };
    window.location.href = map[role] || '/login';
  },

  logout() {
    this.clear();
    window.location.href = '/login';
  },
};

// ── Core Fetch Wrapper ────────────────────────────────────────
/**
 * Make an authenticated API request.
 * @param {string} path  - API path (e.g. '/appointments')
 * @param {object} opts  - fetch options
 * @returns {Promise<any>} parsed JSON response
 * @throws {ApiError}
 */
async function apiFetch(path, opts = {}) {
  const token = Auth.getToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(opts.headers || {}),
  };

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...opts,
      headers,
    });
  } catch (networkErr) {
    throw new ApiError('Network error — is the server running?', 0);
  }

  // Auto-logout on 401
  if (response.status === 401) {
    Auth.clear();
    window.location.href = '/login';
    throw new ApiError('Session expired. Please log in again.', 401);
  }

  // No content (204)
  if (response.status === 204) return null;

  let data;
  try {
    data = await response.json();
  } catch {
    throw new ApiError(`Invalid response from server (status ${response.status})`, response.status);
  }

  if (!response.ok) {
    const msg = typeof data.detail === 'string'
      ? data.detail
      : Array.isArray(data.detail)
        ? data.detail.map(e => e.msg || String(e)).join('; ')
        : data.message || `Request failed (${response.status})`;
    throw new ApiError(msg, response.status, data);
  }

  return data;
}

class ApiError extends Error {
  constructor(message, status = 0, data = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

// ── Convenience Methods ───────────────────────────────────────
const api = {
  get: (path, params) => {
    const url = params
      ? `${path}?${new URLSearchParams(params)}`
      : path;
    return apiFetch(url, { method: 'GET' });
  },

  post: (path, body) => apiFetch(path, {
    method: 'POST',
    body: JSON.stringify(body),
  }),

  put: (path, body) => apiFetch(path, {
    method: 'PUT',
    body: JSON.stringify(body),
  }),

  patch: (path, body) => apiFetch(path, {
    method: 'PATCH',
    body: body !== undefined ? JSON.stringify(body) : undefined,
  }),

  delete: (path) => apiFetch(path, { method: 'DELETE' }),
};

// ── Domain API Functions ──────────────────────────────────────

// Auth
const authApi = {
  login: (email, password) => apiFetch('/auth/login', {
    method: 'POST',
    headers: {},  // no auth needed
    body: JSON.stringify({ email, password }),
  }),

  register: (data) => apiFetch('/auth/register', {
    method: 'POST',
    headers: {},
    body: JSON.stringify(data),
  }),

  me: () => api.get('/auth/me'),
};

// Appointments
const appointmentsApi = {
  list: (params) => api.get('/appointments', params),
  get: (id) => api.get(`/appointments/${id}`),
  create: (data) => api.post('/appointments', data),
  update: (id, data) => api.put(`/appointments/${id}`, data),
  updateStatus: (id, status) => api.patch(`/appointments/${id}/status`, { status }),
  cancel: (id) => api.patch(`/appointments/${id}/cancel`),
  delete: (id) => api.delete(`/appointments/${id}`),
};

// Doctors
const doctorsApi = {
  list: (params) => api.get('/doctors', params),
  get: (id) => api.get(`/doctors/${id}`),
  create: (data) => api.post('/doctors', data),
  update: (id, data) => api.put(`/doctors/${id}`, data),
  delete: (id) => api.delete(`/doctors/${id}`),
};

// Patients
const patientsApi = {
  list: (params) => api.get('/patients', params),
  get: (id) => api.get(`/patients/${id}`),
  create: (data) => api.post('/patients', data),
  delete: (id) => api.delete(`/patients/${id}`),
};

// Monitoring
const monitoringApi = {
  stats: () => api.get('/monitoring/stats'),
  health: () => fetch('/health').then(r => r.json()),
};
