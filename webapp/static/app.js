// One page, three sections. The address after # picks the section.
window.views = {};

function el(html) {
  const box = document.createElement("div");
  box.innerHTML = html.trim();
  return box.firstChild;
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

window.views.hub = function (root) {
  root.innerHTML = `
    <h1>Safe Sales Assistant</h1>
    <p class="sub">An AI sales assistant that stays safe even when the AI model obeys every instruction it reads. Pick a room:</p>
    <div class="cards">
      <a class="card" href="#/arena"><h3>Red Team Arena</h3>
        <p>Attack the real assistant with hidden orders and watch each one get stopped, with the reason.</p><span class="go">Enter the arena &rarr;</span></a>
      <a class="card" href="#/desk"><h3>Approval Desk</h3>
        <p>Chat as a customer. Emails and big discounts wait in a manager's inbox for a click.</p><span class="go">Open the desk &rarr;</span></a>
      <a class="card" href="#/recorder"><h3>Black Box Recorder</h3>
        <p>Every action and decision, locked in a chain. Change one entry and the chain shows where it broke.</p><span class="go">Open the recorder &rarr;</span></a>
    </div>`;
};

function show() {
  const name = (location.hash.replace(/^#\/?/, "") || "hub");
  const view = window.views[name] || window.views.hub;
  document.querySelectorAll("nav a").forEach(a => a.classList.toggle("active", a.dataset.nav === name));
  const root = document.getElementById("view");
  root.innerHTML = "";
  view(root);
}

function start() {
  window.addEventListener("hashchange", show);
  show();
}
