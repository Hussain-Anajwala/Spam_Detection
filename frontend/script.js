document.getElementById("googleLogin").addEventListener("click", async () => {
  try {
    const res = await fetch(`${API_BASE}/auth/login`);
    const data = await res.json();
    if (data.url) {
      window.location.href = data.url;
    }
  } catch (e) {
    alert(e.message);
  }
});
const API_BASE = "http://127.0.0.1:8000";

async function getAuthStatus() {
  const res = await fetch(`${API_BASE}/gmail/status`);
  return res.json();
}

async function logout() {
  await fetch(`${API_BASE}/auth/logout`, { method: "POST" });
}
function showToast(message) {
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = message;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 2500);
}

function getHistory() {
  try {
    return JSON.parse(localStorage.getItem("spamHistory") || "[]");
  } catch {
    return [];
  }
}

function setHistory(items) {
  localStorage.setItem("spamHistory", JSON.stringify(items.slice(0, 20)));
}

function renderHistory() {
  const list = document.getElementById("historyList");
  const items = getHistory();
  list.innerHTML = items
    .map((h) => {
      const klass = (h.label || "ham").toLowerCase();
      const pct = Math.round((h.confidence || 0) * 100);
      const snippet = (h.text || "").slice(0, 120).replace(/</g, "&lt;");
      return `<div class="card ${klass}"><div class="muted">${new Date(h.at).toLocaleString()}</div><div><strong>${h.label}</strong> (${pct}%)</div><div>${snippet}</div></div>`;
    })
    .join("");
}

function addToHistory(entry) {
  const items = getHistory();
  items.unshift({ ...entry, at: Date.now() });
  setHistory(items);
  renderHistory();
}

async function predict(text) {
  const res = await fetch(`${API_BASE}/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail?.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

document.getElementById("checkBtn").addEventListener("click", async () => {
  const text = document.getElementById("emailText").value.trim();
  const result = document.getElementById("result");
  result.className = "result";
  result.classList.add("hidden");
  if (!text) {
    result.textContent = "Please paste email text.";
    result.classList.remove("hidden");
    return;
  }
  result.textContent = "Checking...";
  result.classList.remove("hidden");
  try {
    const data = await predict(text);
    const pct = Math.round((data.confidence || 0) * 100);
    const label = data.label || "?";
    result.textContent = `${label} (${pct}%)`;
    result.classList.add(label.toLowerCase() === "spam" ? "spam" : "ham");
    addToHistory({ text, label, confidence: data.confidence });
    showToast("Prediction added to history");
  } catch (err) {
    result.textContent = err.message;
    result.classList.add("spam");
    showToast("Prediction failed");
  }
});
document.getElementById("clearHistory").addEventListener("click", () => {
  setHistory([]);
  renderHistory();
  showToast("History cleared");
});

renderHistory();
// Refresh auth status on load
(async () => {
  try {
    const res = await fetch(`${API_BASE}/gmail/status`);
    const info = await res.json();
    const email = info.email || "";
    if (info.authenticated && email) {
      authStatus.textContent = `✅ Logged in as ${email}`;
    } else {
      authStatus.textContent = "🔒 Not logged in";
    }
  } catch {
    authStatus.textContent = "🔒 Not logged in";
  }
})();

async function fetchSampleEmails() {
  const res = await fetch(`${API_BASE}/gmail/sample`);
  if (!res.ok) throw new Error(`Failed to load sample emails`);
  return res.json();
}

async function fetchInboxEmails() {
  const res = await fetch(`${API_BASE}/gmail/inbox?max_count=10`);
  if (!res.ok) throw new Error(`Failed to load inbox emails`);
  return res.json();
}

async function analyzeInbox() {
  const res = await fetch(`${API_BASE}/gmail/analyze?max_count=10`);
  if (!res.ok) throw new Error(`Failed to analyze inbox`);
  return res.json();
}

async function predictBatch(texts) {
  const res = await fetch(`${API_BASE}/predict_batch`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ texts }),
  });
  if (!res.ok) throw new Error(`Batch prediction failed`);
  return res.json();
}

const sampleList = document.getElementById("sampleList");
const sampleResults = document.getElementById("sampleResults");
const summary = document.getElementById("summary");
const authStatus = document.getElementById("authStatus");

document.getElementById("loadSample").addEventListener("click", async () => {
  sampleList.innerHTML = "Loading...";
  sampleResults.innerHTML = "";
  try {
    const data = await fetchSampleEmails();
    const items = data.items || [];
    sampleList.innerHTML = items
      .map((m) => `<div class="card"><strong>${m.subject}</strong><div>${m.body}</div></div>`)
      .join("");
  } catch (e) {
    sampleList.textContent = e.message;
  }
});

document.getElementById("analyzeSample").addEventListener("click", async () => {
  sampleResults.innerHTML = "Analyzing...";
  try {
    const cards = sampleList.querySelectorAll(".card");
    const texts = Array.from(cards).map((c) => c.textContent.trim());
    if (!texts.length) {
      sampleResults.textContent = "No samples loaded.";
      return;
    }
    const results = await predictBatch(texts);
    sampleResults.innerHTML = results
      .map((r, i) => {
        const pct = Math.round((r.confidence || 0) * 100);
        const klass = (r.label || "ham").toLowerCase();
        return `<div class="card ${klass}"><strong>Sample ${i + 1}:</strong> ${r.label} (${pct}%)</div>`;
      })
      .join("");
  } catch (e) {
    sampleResults.textContent = e.message;
  }
});

document.getElementById("loadInbox").addEventListener("click", async (e) => {
  e.preventDefault();
  sampleList.innerHTML = "Loading inbox...";
  sampleResults.innerHTML = "";
  try {
    const data = await fetchInboxEmails();
    const items = data.items || [];
    const esc = (s) => (s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    sampleList.innerHTML = items
      .map((m) => `<div class="card"><div class="email-subject">${esc(m.subject)}</div><div class="email-body">${esc(m.body)}</div></div>`)
      .join("");

    // Auto-analyze inbox items via backend summary endpoint
    if (items.length) {
      sampleResults.innerHTML = "Analyzing inbox...";
      const analyzed = await analyzeInbox();
      const results = analyzed.items || [];
      const stats = analyzed.summary || { total: results.length, spam: 0, spam_ratio: 0 };
      sampleResults.innerHTML = results
        .map((r, i) => {
          const pct = Math.round((r.confidence || 0) * 100);
          const klass = (r.label || "ham").toLowerCase();
          const badge = `<span class=\"badge ${klass}\">${r.label} ${pct}%</span>`;
          return `<div class=\"card\"><div class=\"email-subject\">Inbox ${i + 1}: ${esc(r.subject)} ${badge}</div><div class=\"email-body\">${esc(r.body)}</div></div>`;
        })
        .join("");
      const summary = document.getElementById("summary");
      summary.classList.remove("hidden");
      summary.className = `result ${stats.spam_ratio >= 0.5 ? "spam" : "ham"}`;
      const pctSpam = Math.round((stats.spam_ratio || 0) * 100);
      summary.textContent = `Total: ${stats.total} — Spam: ${stats.spam} (${pctSpam}%)`;
    }
  } catch (e) {
    sampleList.textContent = e.message;
  }
});

document.getElementById("logoutBtn").addEventListener("click", async () => {
  await fetch(`${API_BASE}/auth/logout`, { method: "POST" });
  showToast("Logged out");
  try {
    const res = await fetch(`${API_BASE}/gmail/status`);
    const info = await res.json();
    const email = info.email || "";
    if (info.authenticated && email) {
      authStatus.textContent = `✅ Logged in as ${email}`;
    } else {
      authStatus.textContent = "🔒 Not logged in";
    }
  } catch {
    authStatus.textContent = "🔒 Not logged in";
  }
});





