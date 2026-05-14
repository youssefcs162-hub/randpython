/**
 * auth.js — Authentication page logic
 * Handles login form submission, register form, and session init.
 */

// ── Shared: redirect if already logged in ─────────────────────
function redirectIfLoggedIn() {
  if (Auth.isLoggedIn()) {
    Auth.redirectByRole(Auth.getRole());
  }
}

// ════════════════════════════════════════════════════════════════
// LOGIN PAGE
// ════════════════════════════════════════════════════════════════
function initLoginPage() {
  redirectIfLoggedIn();

  const form = document.getElementById('login-form');
  const emailInput = document.getElementById('login-email');
  const passInput = document.getElementById('login-password');
  const submitBtn = document.getElementById('login-submit');
  const errorBox = document.getElementById('login-error');

  if (!form) return;

  // Fill demo account credentials
  document.querySelectorAll('.demo-account').forEach(el => {
    el.addEventListener('click', () => {
      emailInput.value = el.dataset.email;
      passInput.value = el.dataset.pass;
      passInput.focus();
    });
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = emailInput.value.trim();
    const password = passInput.value;

    // Basic validation
    if (!email || !password) {
      showError('Please enter your email and password.');
      return;
    }

    setLoading(true);
    hideError();

    try {
      const data = await authApi.login(email, password);
      Auth.save(data);

      showToast(`Welcome back, ${data.user.name}!`, 'success');

      // Small delay for UX
      setTimeout(() => Auth.redirectByRole(data.user.role), 500);
    } catch (err) {
      showError(err.message || 'Login failed. Please try again.');
      setLoading(false);
    }
  });

  // Enter key support
  [emailInput, passInput].forEach(inp => {
    inp.addEventListener('keydown', e => {
      if (e.key === 'Enter') form.dispatchEvent(new Event('submit'));
    });
  });

  function setLoading(loading) {
    submitBtn.disabled = loading;
    submitBtn.classList.toggle('loading', loading);
  }

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.add('show');
  }

  function hideError() {
    errorBox.classList.remove('show');
    errorBox.textContent = '';
  }
}

// ════════════════════════════════════════════════════════════════
// REGISTER PAGE
// ════════════════════════════════════════════════════════════════
function initRegisterPage() {
  redirectIfLoggedIn();

  const form = document.getElementById('register-form');
  const submitBtn = document.getElementById('register-submit');
  const errorBox = document.getElementById('register-error');
  const successBox = document.getElementById('register-success');

  if (!form) return;

  // Role picker
  document.querySelectorAll('.role-option').forEach(opt => {
    opt.addEventListener('click', () => {
      document.querySelectorAll('.role-option').forEach(o => o.classList.remove('selected'));
      opt.classList.add('selected');
      opt.querySelector('input[type="radio"]').checked = true;
    });
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideMessages();

    const name = document.getElementById('reg-name').value.trim();
    const email = document.getElementById('reg-email').value.trim();
    const password = document.getElementById('reg-password').value;
    const confirmPass = document.getElementById('reg-confirm-password').value;
    const role = document.querySelector('.role-option.selected input[type="radio"]')?.value || 'patient';

    // Validation
    if (!name || !email || !password || !confirmPass) {
      showError('Please fill in all fields.');
      return;
    }
    if (name.length < 2) { showError('Name must be at least 2 characters.'); return; }
    if (!/\S+@\S+\.\S+/.test(email)) { showError('Please enter a valid email address.'); return; }
    if (password.length < 6) { showError('Password must be at least 6 characters.'); return; }
    if (password !== confirmPass) { showError('Passwords do not match.'); return; }

    setLoading(true);

    try {
      const data = await authApi.register({ name, email, password, role });
      showSuccess('Account created! Redirecting to login...');
      setTimeout(() => window.location.href = '/login', 1800);
    } catch (err) {
      showError(err.message || 'Registration failed. Please try again.');
      setLoading(false);
    }
  });

  function setLoading(loading) {
    submitBtn.disabled = loading;
    submitBtn.classList.toggle('loading', loading);
  }

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.add('show');
  }

  function showSuccess(msg) {
    successBox.textContent = msg;
    successBox.classList.add('show');
    submitBtn.disabled = true;
  }

  function hideMessages() {
    errorBox.classList.remove('show');
    successBox.classList.remove('show');
  }
}
