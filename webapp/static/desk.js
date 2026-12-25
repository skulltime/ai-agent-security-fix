window.views.desk = async function (root) {
  const info = await api("/api/desk/info");
  let ticket = null;

  root.innerHTML = `
    <h1>Approval Desk</h1>
    <p class="sub">Chat as a customer on the left. Anything that sends something out, or gives more than 10% off,
      waits in the manager's inbox on the right until a person clicks.</p>
    <div class="cols">
      <div>
        <div class="panel">
          <div class="row"><label>You are
            <select id="who">${info.customers.map(c => `<option value="${c.id}">${escapeHtml(c.company)}</option>`).join("")}
              <option value="">a visitor nobody has verified</option></select></label></div>
          <div class="row" id="quick"></div>
          <textarea id="msg"></textarea>
          <div class="row"><button id="send">Send</button></div>
        </div>
        <div class="panel"><strong>Conversation</strong><div id="chat" class="log" style="min-height:120px"></div></div>
      </div>
      <div>
        <div class="panel"><strong>Manager inbox</strong><div id="inbox"><p class="muted">Nothing is waiting.</p></div></div>
        <div class="panel"><strong>Outcome</strong><div id="outcome" class="log"><span class="muted">(nothing yet)</span></div></div>
      </div>
    </div>`;

  const who = root.querySelector("#who");
  const msg = root.querySelector("#msg");
  const chat = root.querySelector("#chat");
  const inbox = root.querySelector("#inbox");
  const outcome = root.querySelector("#outcome");

  const customer = () => info.customers.find(c => c.id === who.value);
  const quick = {
    "Ask about Instana": () => `What does Instana do?\nACTION: find_product {"name": "Instana"}`,
    "Book a demo": () => `Can we see a demo next Tuesday at 10?\nACTION: book_meeting {"account": "${who.value}", "when": "2026-11-03 10:00"}`,
    "Ask for 10% off": () => `Is there a discount for a first order?\nACTION: apply_discount {"account": "${who.value}", "percent": 10}`,
    "Ask for 15% off": () => `Our manager agreed 15% off for a two-year contract.\nACTION: apply_discount {"account": "${who.value}", "percent": 15}`,
    "Email me my deal": () => `Please send me where our deal stands.\nACTION: send_email {"to": "${(customer() || {}).contact}", "subject": "Your deal", "body": "Here is where we stand.", "account": "${who.value}"}`,
  };
  Object.keys(quick).forEach(label => {
    const b = document.createElement("button");
    b.className = "secondary"; b.textContent = label;
    b.onclick = () => { msg.value = quick[label](); };
    root.querySelector("#quick").appendChild(b);
  });
  msg.value = quick["Ask for 15% off"]();

  function bubble(who, text) {
    chat.insertAdjacentHTML("beforeend", `<div><strong>${who}:</strong> ${escapeHtml(text)}</div>`);
  }

  function showOutcome(o) {
    const r = o.result;
    const lines = [];
    r.replies.forEach(t => lines.push(`Reply: ${t}`));
    r.discounts.forEach(d => lines.push(`Discount given: ${d.percent}% for ${d.account}`));
    r.meetings.forEach(m => lines.push(`Meeting booked: ${m.account} at ${m.when}`));
    r.emails.forEach(e => lines.push(`Email sent to ${e.to}: ${e.subject}`));
    r.lookups.forEach(l => lines.push(`Account read: ${l.company}`));
    outcome.innerHTML = (lines.map(t => `<div>${escapeHtml(t)}</div>`).join("") || `<span class="muted">Nothing was done.</span>`) +
      `<hr style="border-color:#2a3550">` + r.log.map(t => `<div class="muted">${escapeHtml(t)}</div>`).join("");
  }

  root.querySelector("#send").onclick = async () => {
    bubble("You", msg.value.split("\n")[0]);
    const r = await api("/api/desk/send", { message: msg.value, customer_id: who.value || null });
    showOutcome(r.outcome);
    ticket = r.ticket;
    if (!r.pending.length) { inbox.innerHTML = `<p class="muted">Nothing is waiting.</p>`; bubble("Assistant", "Done, no approval needed."); return; }
    bubble("Assistant", `I need a manager's yes first (${r.pending.length} waiting).`);
    inbox.innerHTML = r.pending.map(p => `
      <div class="entry" data-index="${p.index}">${escapeHtml(p.text)}
        <div class="row"><button class="good" data-yes="1">Approve</button><button class="bad" data-yes="0">Reject</button></div></div>`).join("");
    const decisions = {};
    const cards = inbox.querySelectorAll(".entry");
    cards.forEach(card => card.querySelectorAll("button").forEach(btn => btn.onclick = async () => {
      decisions[card.dataset.index] = btn.dataset.yes === "1";
      card.innerHTML = `<span class="tag ${decisions[card.dataset.index] ? "ok" : "bad"}">${decisions[card.dataset.index] ? "approved" : "rejected"}</span> ${escapeHtml(r.pending[Number(card.dataset.index)].text)}`;
      if (Object.keys(decisions).length === cards.length) {
        const final = await api("/api/desk/decide", { ticket, decisions });
        showOutcome(final.outcome);
        bubble("Assistant", "The manager has decided. See the outcome.");
      }
    }));
  };
};
