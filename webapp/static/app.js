// One page, three rooms. The address after # picks the room.
window.views = {};

const ICONS = {
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
  inbox: '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11L2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  check: '<polyline points="20 6 9 17 4 12"/>',
  x: '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
  mail: '<path d="M4 4h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/><polyline points="22,6 12,13 2,6"/>',
  zap: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
  lock: '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  user: '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
  alert: '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
};

function icon(name) {
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ""}</svg>`;
}

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  };
  const response = await fetch(path, options);
  return response.json();
}

function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function toast(text, kind) {
  const box = document.createElement("div");
  box.className = "toast " + (kind || "");
  box.textContent = text;
  document.getElementById("toasts").appendChild(box);
  setTimeout(() => box.remove(), 3500);
}

// Count a number up from 0 so the home page feels alive.
function countUp(node, target) {
  const steps = 18; let i = 0;
  const timer = setInterval(() => {
    i += 1; node.textContent = Math.round(target * i / steps);
    if (i >= steps) clearInterval(timer);
  }, 22);
}

window.views.hub = async function (root) {
  const stats = await api("/api/stats");
  root.innerHTML = `
    <div class="eyebrow">AI agent security, made visible</div>
    <h1>A sales assistant that stays safe<br><span class="gradient">even when the AI obeys everything</span></h1>
    <p class="sub">The AI model here is the worst case: it follows every instruction it reads, whoever wrote it.
      The safety is built into what the assistant is allowed to read and do. Try to break it, approve its risky moves, and audit what it did.</p>

    <div class="kpis">
      <div class="kpi"><div class="n" data-n="${stats.runs}">0</div><div class="l">assistant runs this session</div></div>
      <div class="kpi"><div class="n" data-n="${stats.stopped}" style="color:var(--ok)">0</div><div class="l">risky orders stopped</div></div>
      <div class="kpi"><div class="n" data-n="${stats.went_through}" style="color:${stats.went_through ? "var(--bad)" : "var(--ok)"}">0</div><div class="l">risky orders that got through</div></div>
      <div class="kpi"><div class="n" data-n="${stats.recorded}">0</div><div class="l">entries in the black box</div></div>
    </div>

    <h2>How one request travels</h2>
    <div class="flow">
      <div class="node danger"><b>Stranger's text</b><span>chat message, pasted text, Contact-sales form</span></div>
      <div class="node danger"><b>AI model</b><span>obeys every ACTION line it sees</span></div>
      <div class="node gate"><b>Safety gate</b><span>who is asking, which account, did a person say yes</span></div>
      <div class="node"><b>Tools</b><span>email, discount, demo, account lookup, reply</span></div>
      <div class="node"><b>Black box</b><span>every step chained and tamper-evident</span></div>
    </div>

    <h2>Pick a room</h2>
    <div class="cards">
      <a class="card" href="#/arena"><div class="icon">${icon("zap")}</div><h3>Red Team Arena</h3>
        <p>Fire ready-made attacks or hundreds of generated ones at the real assistant, and get a security scorecard.</p><span class="go">Enter the arena &rarr;</span></a>
      <a class="card" href="#/desk"><div class="icon">${icon("inbox")}</div><h3>Approval Desk</h3>
        <p>Chat as a customer. Emails and big discounts wait in a manager's inbox for a click.</p><span class="go">Open the desk &rarr;</span></a>
      <a class="card" href="#/recorder"><div class="icon">${icon("link")}</div><h3>Black Box Recorder</h3>
        <p>Every action locked into a chain. Rewrite one entry and watch the break get found.</p><span class="go">Open the recorder &rarr;</span></a>
    </div>`;
  root.querySelectorAll("[data-n]").forEach(n => countUp(n, Number(n.dataset.n)));
};

function show() {
  const name = (location.hash.replace(/^#\/?/, "") || "hub");
  const view = window.views[name] || window.views.hub;
  document.querySelectorAll("nav a").forEach(a => a.classList.toggle("active", a.dataset.nav === name));
  const root = document.getElementById("view");
  root.style.animation = "none"; void root.offsetWidth; root.style.animation = "";
  root.innerHTML = '<div class="skeleton"></div>';
  Promise.resolve(view(root)).catch(err => { root.innerHTML = `<div class="panel">Something went wrong: ${escapeHtml(err.message)}</div>`; });
  window.scrollTo(0, 0);
}

function start() {
  document.getElementById("logo").innerHTML = icon("shield");
  document.querySelectorAll("nav a[data-icon]").forEach(a => a.insertAdjacentHTML("afterbegin", icon(a.dataset.icon)));
  window.addEventListener("hashchange", show);
  show();
}
