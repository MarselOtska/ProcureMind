const $ = (id) => document.getElementById(id);
const esc = (x) =>
  String(x)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
const pct = (x) => (100 * x).toFixed(1) + "%";
const table = (heads, rows) =>
  '<div class="scroll"><table><thead><tr>' +
  heads.map((h) => "<th>" + h + "</th>").join("") +
  "</tr></thead><tbody>" +
  rows
    .map((r) => "<tr>" + r.map((v) => "<td>" + v + "</td>").join("") + "</tr>")
    .join("") +
  "</tbody></table></div>";
const stats = (items) =>
  '<div class="metrics">' +
  items
    .map(
      ([a, b]) =>
        '<div><span class="muted">' + a + "</span><b>" + b + "</b></div>",
    )
    .join("") +
  "</div>";
async function api(url, opts) {
  const r = await fetch(url, opts),
    data = await r.json();
  if (!r.ok)
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : "Check the form and try again.",
    );
  return data;
}
function error(e) {
  $("status").textContent = e.message;
}
async function investigate(file) {
  $("status").textContent =
    "Checking the invoice against local SAP CAP records…";
  $("detail").innerHTML = "";
  try {
    const r = await api("/investigate", { method: "POST", body: file });
    const f = r.invoice,
      o = r.order,
      fmt = (x) =>
        x === null
          ? "Unavailable"
          : Number(x).toLocaleString("en-GB", {
              style: "currency",
              currency: "EUR",
            });
    const delta = (x) => (x === null ? "Missing" : (x > 0 ? "+" : "") + x);
    $("detail").innerHTML =
      `<div class="grid casegrid"><article><div class="row"><h2>Source document</h2><span class="muted">Extracted text · 1 / 1</span></div>
 <div class="doc"><h2>RECHNUNG</h2>${Object.entries(f)
   .map(
     ([k, v]) =>
       `<div class="${["Menge", "Netto"].includes(k) ? "marked" : ""}"><span>${esc(k)}</span><b>${esc(v)}</b></div>`,
   )
   .join("")}</div>
 <div class="sub">German PDF · Native text extraction · Case #${r.id}</div></article>
 <div><article><div class="row"><h2>Three-way match</h2><span class="warn">${esc(r.flags.join(" · "))} · Review required</span></div>
 ${table(
   ["Record", "Units", "Unit price", "Net amount"],
   [
     [
       "Invoice " + esc(r.number),
       esc(f.Menge),
       esc(f.Einzelpreis),
       esc(f.Netto) + " " + esc(f.Waehrung),
     ],
     ["Order " + o.ID, o.quantity, fmt(o.price), fmt(o.price * o.quantity)],
     [
       "Receipt " + r.receipts.map((x) => esc(x.ID)).join(", "),
       r.received ?? "Missing",
       "—",
       "—",
     ],
   ],
 )}
 <div class="pad"><h3>Reconciliation findings</h3><div class="callout"><b>${delta(r.overOrder)} units vs order &nbsp; · &nbsp; ${delta(r.overReceipt)} units vs receipt</b><p>Net variance against the purchase order &nbsp; <strong>${fmt(r.netVariance)}</strong></p></div>
 <p id="prediction"><button id="predict" class="link">Compare with local LoRA →</button></p><br><small>RHEINWERK PURCHASING POLICY &nbsp; / &nbsp; V3</small>${r.evidence.map((e) => "<p>" + esc(e) + "</p>").join("")}</div></article>
 <article class="pad"><h2>Reviewer decision</h2><p>Record a local decision. No messages or payments will be sent.</p>
 <form><select aria-label="Decision"><option>Request clarification</option><option>Route to procurement</option><option>Escalate</option></select>
 <textarea aria-label="Reason" placeholder="Add your reason…" required minlength="3" maxlength="500"></textarea>
 <div class="row" style="padding:12px 0 0;border:0"><details><summary>Supplier draft</summary><p>Please confirm the figures on ${esc(r.number)} against order ${o.ID}. We recorded ${r.received ?? "no confirmed"} units received and ${esc(f.Menge)} invoiced. Please provide supporting documents.</p></details><button class="primary">Record decision</button></div></form></article></div></div>`;
    $("status").textContent = "";
    $("predict").onclick = async () => {
      $("prediction").textContent = "Loading local model…";
      try {
        $("prediction").textContent =
          "SmolLM2 + LoRA · Advisory prediction: " +
          (await api("/prediction/" + r.id)).label;
      } catch (e) {
        $("prediction").textContent = e.message;
      }
    };
    document.querySelector("form").onsubmit = async (e) => {
      e.preventDefault();
      const form = e.target;
      try {
        await api("/review/" + r.id, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action: form.querySelector("select").value,
            note: form.querySelector("textarea").value,
          }),
        });
        form.innerHTML =
          '<p role="status">Decision saved to the audit trail.</p>';
      } catch (e) {
        error(e);
      }
    };
  } catch (e) {
    error(e);
  }
}
$("upload").onclick = () => $("file").click();
$("file").onchange = (e) => {
  if (e.target.files.length) investigate(e.target.files[0]);
  e.target.value = "";
};
async function lab() {
  const d = await api("/results.json");
  const runs = d.runs;
  $("results").innerHTML =
    stats([
      ["Training cases", d.train],
      ["Validation cases", d.validation],
      ["Frozen test cases", d.test],
      [
        "Trainable parameters",
        d.trainable?.toLocaleString("en-US") ?? "Pending",
      ],
    ]) +
    `
 <div class="grid"><article><div class="row"><h2>Experiment comparison</h2><span class="muted">Macro F1 · higher is better</span></div>
 ${table(
   ["Experiment", "Macro F1", "Critical recall", "P50 ms", "P95 ms"],
   runs.map((r, i) => [
     `<button class="link" data-run="${i}">${esc(r.name)}</button>`,
     `<span class="bar"><i style="width:${pct(r.f1)}"></i></span>${pct(r.f1)}`,
     pct(r.critical),
     ...[r.p50, r.p95].map((x) => (x < 0.01 ? "&lt;0.01" : x.toFixed(2))),
   ]),
 )}
 <div class="sub">Critical recall averages excess quantity and missing receipt recall. Local compute cost was not measured.</div></article>
 <article id="matrix"></article></div>
 <article><div class="row"><h2>Prediction explorer</h2><div class="buttons"><label><input id="errors" type="checkbox"> Errors only</label><span id="count"></span></div></div><div id="examples"></div></article>
 <p>${d.model} · ${d.device.toUpperCase()} · Seed ${d.seed} · Synthetic single-label cases · Test SHA-256 ${d.sha256.slice(0, 12)}</p>`;
  function choose(i) {
    const r = runs[i];
    document
      .querySelectorAll("[data-run]")
      .forEach((b) =>
        b.closest("tr").classList.toggle("selected", +b.dataset.run === i),
      );
    $("matrix").innerHTML =
      `<div class="row"><h2>${r.name}</h2><span class="muted">Confusion matrix</span></div><div class="matrix">${table(
        ["Actual ↓", "M", "Q", "P", "R"],
        r.matrix.map((row, j) => [
          d.labels[j],
          ...row.map(
            (n, k) =>
              `<b style="color:${!n ? "#91a1b3" : j === k ? "#087354" : "#ac4500"}">${n}</b>`,
          ),
        ]),
      )}</div><div class="sub">Predicted columns follow row order.<br>Macro F1 &nbsp; EN ${pct(r.EN)} &nbsp; / &nbsp; DE ${pct(r.DE)}</div><div class="pad"><small>TRAINING RUN</small><p>${d.model} · LoRA rank 8<br>Selected epoch ${d.selected ?? "pending"} of 3 · ${Math.round(d.seconds || 0)} s</p></div>`;
    function show() {
      const rows = d.cases.flatMap((c, j) =>
        $("errors").checked && c.target === r.pred[j]
          ? []
          : [
              [
                c.lang,
                esc(c.text),
                d.labels[c.target],
                d.labels[r.pred[j]],
                c.target === r.pred[j] ? "Correct" : "Error",
              ],
            ],
      );
      $("count").textContent = rows.length + " cases";
      $("examples").innerHTML = rows.length
        ? table(
            ["Language", "Normalized facts", "Expected", r.name, "Result"],
            rows,
          )
        : '<p class="pad">No errors in this sample.</p>';
    }
    $("errors").onchange = show;
    show();
  }
  document
    .querySelectorAll("[data-run]")
    .forEach((b) => (b.onclick = () => choose(+b.dataset.run)));
  choose(
    Math.max(
      0,
      runs.findIndex((r) => r.name === "LoRA"),
    ),
  );
}
async function route() {
  const id = ["lab", "audit"].includes(location.hash.slice(1))
    ? location.hash.slice(1)
    : "case";
  document.querySelectorAll("section").forEach((s) => (s.hidden = s.id !== id));
  document
    .querySelectorAll("nav button")
    .forEach((b) => b.classList.toggle("active", b.dataset.view === id));
  $("status").textContent = "";
  if (id === "lab") await lab();
  if (id === "case" && !$("detail").children.length)
    await investigate(await (await fetch("invoice.pdf")).blob());
  if (id === "audit")
    $("events").innerHTML = table(
      ["UTC", "Case · Event", "Reason"],
      (await api("/history")).map((row) => row.map((x) => esc(x ?? "—"))),
    );
}
document
  .querySelectorAll("nav button")
  .forEach((b) => (b.onclick = () => (location.hash = b.dataset.view)));
window.onhashchange = () => route().catch(error);
route().catch(error);
