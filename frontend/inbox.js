import { API_BASE, showToast, getAuthStatus, logout } from './common.js';

const sampleList = document.getElementById('sampleList');
const sampleResults = document.getElementById('sampleResults');
const summary = document.getElementById('summary');
const authStatus = document.getElementById('authStatus');

async function fetchInboxEmails() {
  const res = await fetch(`${API_BASE}/gmail/inbox?max_count=10`);
  if (!res.ok) throw new Error('Failed to load inbox emails');
  return res.json();
}

async function analyzeInbox() {
  const res = await fetch(`${API_BASE}/gmail/analyze?max_count=10`);
  if (!res.ok) throw new Error('Failed to analyze inbox');
  return res.json();
}

document.getElementById('googleLogin').addEventListener('click', async () => {
  try {
    const res = await fetch(`${API_BASE}/auth/login`);
    const data = await res.json();
    if (data.url) window.location.href = data.url;
  } catch (e) {
    alert(e.message);
  }
});

document.getElementById('logoutBtn').addEventListener('click', async () => {
  await logout();
  showToast('Logged out');
  await refreshAuthStatus();
});

async function refreshAuthStatus() {
  try {
    const info = await getAuthStatus();
    const email = info.email || '';
    if (info.authenticated && email) authStatus.textContent = `✅ Logged in as ${email}`;
    else authStatus.textContent = '🔒 Not logged in';
  } catch {
    authStatus.textContent = '🔒 Not logged in';
  }
}

document.getElementById('loadInbox').addEventListener('click', async (e) => {
  e.preventDefault();
  sampleList.innerHTML = 'Loading inbox...';
  sampleResults.innerHTML = '';
  try {
    const data = await fetchInboxEmails();
    const items = data.items || [];
    const esc = (s) => (s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    sampleList.innerHTML = items
      .map((m) => `<div class="card"><div class="email-subject">${esc(m.subject)}</div><div class="email-body">${esc(m.body)}</div></div>`)
      .join('');

    if (items.length) {
      sampleResults.innerHTML = 'Analyzing inbox...';
      const analyzed = await analyzeInbox();
      const results = analyzed.items || [];
      const stats = analyzed.summary || { total: results.length, spam: 0, spam_ratio: 0 };
      sampleResults.innerHTML = results
        .map((r, i) => {
          const pct = Math.round((r.confidence || 0) * 100);
          const klass = (r.label || 'ham').toLowerCase();
          const badge = `<span class=\"badge ${klass}\">${r.label} ${pct}%</span>`;
          return `<div class=\"card\"><div class=\"email-subject\">Inbox ${i + 1}: ${esc(r.subject)} ${badge}</div><div class=\"email-body\">${esc(r.body)}</div></div>`;
        })
        .join('');
      summary.classList.remove('hidden');
      summary.className = `result ${stats.spam_ratio >= 0.5 ? 'spam' : 'ham'}`;
      const pctSpam = Math.round((stats.spam_ratio || 0) * 100);
      summary.textContent = `Total: ${stats.total} — Spam: ${stats.spam} (${pctSpam}%)`;
    }
  } catch (e) {
    sampleList.textContent = e.message;
  }
});

(async () => {
  await refreshAuthStatus();
})();


