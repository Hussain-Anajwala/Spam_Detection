export const API_BASE = "http://127.0.0.1:8000";

export function showToast(message) {
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = message;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 2500);
}

export async function getAuthStatus() {
  const res = await fetch(`${API_BASE}/gmail/status`);
  return res.json();
}

export async function logout() {
  await fetch(`${API_BASE}/auth/logout`, { method: "POST" });
}

export function mountNav(active) {
  const nav = document.createElement("div");
  nav.className = "nav";
  nav.innerHTML = `<div class="wrap"><div><a href="/ui/">📫 Spam Detector</a></div><div class="links"><a href="/ui/" class="${active === "check" ? "active" : ""}">Check</a><a href="/ui/inbox.html" class="${active === "inbox" ? "active" : ""}">Inbox</a></div></div>`;
  document.body.prepend(nav);
}

