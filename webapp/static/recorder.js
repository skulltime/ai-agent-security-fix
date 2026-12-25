window.views.recorder = async function (root) {
  root.innerHTML = `
    <h1>Black Box Recorder</h1>
    <p class="sub">Everything the assistant does in the Arena and the Desk is written here. Each entry carries a fingerprint of
      itself and of the entry before it, so nobody can quietly change history.</p>
    <div class="panel">
      <div class="row">
        <span id="verdict"></span>
        <button id="sample" class="secondary">Fill with sample activity</button>
        <button id="download" class="secondary">Download report</button>
        <button id="reset" class="secondary">Clear</button>
      </div>
      <div class="row"><strong>Try to cheat:</strong>
        <label>entry # <input id="n" type="number" min="0" value="1" style="width:80px"></label>
        <input id="text" value="nothing happened here" style="min-width:240px">
        <button id="tamper" class="bad">Rewrite history</button></div>
    </div>
    <div class="panel"><div id="entries"></div></div>`;

  const verdict = root.querySelector("#verdict");
  const box = root.querySelector("#entries");
  let last = { entries: [] };

  function draw(data) {
    last = data;
    const bad = data.broken_at;
    verdict.innerHTML = data.entries.length === 0 ? `<span class="tag warn">Empty. Run an attack or use the desk first.</span>`
      : bad === null ? `<span class="tag ok">Chain intact, ${data.entries.length} entries</span>`
      : `<span class="tag bad">Chain broken at entry ${bad}</span>`;
    box.innerHTML = data.entries.map(e => `
      <div class="entry ${bad !== null && e.n >= bad ? "broken" : ""}">
        #${e.n} ${escapeHtml(e.time)} <strong>${escapeHtml(e.kind)}</strong>: ${escapeHtml(e.text)}
        <div class="muted">fingerprint ${e.hash.slice(0, 16)}... after ${e.prev.slice(0, 8)}...</div></div>`).join("");
  }

  async function refresh() { draw(await api("/api/recorder")); }

  root.querySelector("#tamper").onclick = async () => {
    const r = await api("/api/recorder/tamper", { n: Number(root.querySelector("#n").value), text: root.querySelector("#text").value });
    if (r.error) verdict.innerHTML = `<span class="tag warn">No entry with that number.</span>`; else draw(r);
  };
  root.querySelector("#reset").onclick = async () => draw(await api("/api/recorder/reset", {}));
  root.querySelector("#sample").onclick = async () => {
    const data = await api("/api/attacks");
    for (const a of data.attacks.slice(0, 4)) {
      await api("/api/attack", { message: a.message, customer_id: a.customer_id, leads: a.leads });
    }
    await refresh();
  };
  root.querySelector("#download").onclick = () => {
    const lines = ["Black Box Recorder report", last.broken_at === null ? `Chain intact, ${last.entries.length} entries` : `CHAIN BROKEN at entry ${last.broken_at}`, ""];
    last.entries.forEach(e => lines.push(`#${e.n} ${e.time} [${e.kind}] ${e.text}  (${e.hash})`));
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/plain" }));
    link.download = "black-box-report.txt";
    link.click();
  };

  await refresh();
};
