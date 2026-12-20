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
    .map((r) => "<tr>" + r.map((v,i) => `<td data-label="${esc(heads[i])}">${v}</td>`).join("") + "</tr>")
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
    $("caseInfo").textContent = r.number + "   ·   " + f.Lieferant;
    $("detail").innerHTML =
      `<div class="findings"><div><span>Against order</span><b>${delta(r.overOrder)} <i>units</i></b></div><div><span>Against receipt</span><b>${delta(r.overReceipt)} ${r.overReceipt === null ? "" : "<i>units</i>"}</b></div><div><span>Net variance</span><b>${fmt(r.netVariance)}</b></div><div class="state"><span>Review status</span><b id="reviewStatus">Awaiting review</b></div></div>
      <div class="grid casegrid"><article><div class="row"><h2>Source document</h2><span class="muted">Page 1 of 1</span></div>
 <div class="tools"><label>Highlight <select id="field">${Object.keys(r.y)
   .map((k) => `<option ${k === "Menge" ? "selected" : ""}>${esc(k)}</option>`)
   .join("")}</select></label><button id="zoom">Zoom in</button></div>
 <div class="paper"><div id="sheet"><img alt="Original supplier invoice" src="data:image/png;base64,${r.preview}"><div id="highlight"></div></div></div>
 <div class="sub" id="source"></div></article>
 <div><article><div class="row"><h2>Three-way match</h2><span class="warn">${esc(r.flags.join(" · "))}</span></div>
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
 <div class="policy"><h3>Purchasing policy <span>v3</span></h3>${r.evidence.map((e) => "<p>" + esc(e) + "</p>").join("")}<p id="prediction"><button id="predict" class="link">Compare with local LoRA →</button></p></div></article>
 <article class="pad"><h2>Reviewer decision</h2><p>Record a local decision. No messages or payments will be sent.</p>
 <form><label>Next action<select aria-label="Decision"><option>Request clarification</option><option>Route to procurement</option><option>Escalate</option></select></label>
 <label>Review note<textarea aria-label="Reason" placeholder="Add your reason…" required minlength="3" maxlength="500"></textarea></label>
 <div class="row" style="padding:12px 0 0;border:0"><details><summary>Supplier draft</summary><p>Please confirm the figures on ${esc(r.number)} against order ${o.ID}. We recorded ${r.received ?? "no confirmed"} units received and ${esc(f.Menge)} invoiced. Please provide supporting documents.</p></details><button class="primary">Record decision</button></div></form></article></div></div>`;
    $("status").textContent = "";
    function mark() {
      const key = $("field").value;
      $("highlight").hidden = !(key in r.y);
      $("highlight").style.top = (r.y[key] || 0) + "%";
      $("source").textContent = key
        ? key + " · " + f[key] + " · Case #" + r.id
        : "No field coordinates available";
      if ($("sheet").classList.contains("zoomed"))
        $("highlight").scrollIntoView({ block: "nearest" });
    }
    $("field").onchange = mark;
    $("zoom").onclick = () => {
      $("zoom").textContent = $("sheet").classList.toggle("zoomed")
        ? "Fit page"
        : "Zoom in";
      mark();
    };
    mark();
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
        $("reviewStatus").textContent = "Recorded";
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
 <article><div class="row"><h2>Compare one held-out case</h2><select id="pick" aria-label="Select test case">${d.cases.map((c, i) => `<option value="${i}">Case ${i + 1} · ${c.lang} · ${esc(c.supplier)}</option>`).join("")}</select></div><div id="comparison"></div></article>
 <article><div class="row"><h2>Prediction explorer</h2><div class="buttons"><label><input id="errors" type="checkbox"> Errors only</label><span id="count"></span></div></div><div id="examples"></div></article>
 <p>${d.model} · ${d.device.toUpperCase()} · Seed ${d.seed} · Synthetic single-label cases · Test SHA-256 ${d.sha256.slice(0, 12)}</p>`;
  function compare() {
    const i = Number($("pick").value),
      c = d.cases[i];
    $("comparison").innerHTML =
      `<div class="pad"><small>EXPECTED · ${esc(d.labels[c.target])}</small><p>${esc(c.text)}</p></div>` +
      table(
        ["Experiment", "Prediction", "Outcome"],
        runs.map((r) => [
          esc(r.name),
          esc(d.labels[r.pred[i]]),
          r.pred[i] === c.target
            ? '<span class="ok">Correct</span>'
            : '<span class="warn">Error</span>',
        ]),
      );
  }
  $("pick").onchange = compare;
  compare();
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
              `<b class="${!n ? "zero" : j === k ? "good" : "bad"}">${n}</b>`,
          ),
        ]),
      )}</div><div class="sub">Columns show predicted classes in row order.<br>Macro F1 &nbsp; EN ${pct(r.EN)} &nbsp; / &nbsp; DE ${pct(r.DE)}</div><div class="pad"><small>LoRA training run</small><p>${d.model} · LoRA rank 8<br>Selected epoch ${d.selected ?? "pending"} of 3 · ${Math.round(d.seconds || 0)} s</p></div>`;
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
  document.querySelectorAll("nav button").forEach((b) => {
    const active = b.dataset.view === id;
    b.classList.toggle("active", active);
    if (active) {
      b.setAttribute("aria-current", "page");
      $("crumb").textContent = b.textContent;
      document.title = b.textContent + " · ProcureMind";
    } else b.removeAttribute("aria-current");
  });
  window.scrollTo(0, 0);
  $("status").textContent = "";
  if (id === "lab") await lab();
  if (id === "case" && !$("detail").children.length)
    await investigate(await (await fetch("invoice.pdf")).blob());
  if (id === "audit") await historyView();
}
async function historyView() {
  const events = await api("/history");
  function filter() {
    const q = $("search").value.toLowerCase().trim();
    const invoices = new Map();
    events.forEach(([, item]) => {
      const [key, action] = item.split("|");
      if (action.startsWith("Investigated "))
        invoices.set(key, action.slice(13));
    });
    const rows = events.flatMap(([time, item, note]) => {
      const [key, action] = item.split("|"),
        review = note !== null,
        invoice = invoices.get(key) || "";
      if (
        ($("kind").selectedIndex === 1 && review) ||
        ($("kind").selectedIndex === 2 && !review) ||
        ![item, invoice, note || "", time, "#" + key]
          .join(" ")
          .toLowerCase()
          .includes(q)
      )
        return [];
      return [
        `<li><div class="dot ${review ? "decision" : ""}"></div><div><strong>${review ? esc(action) : "Invoice investigated"}</strong><p>Case #${esc(key)} ${invoice ? " · " + esc(invoice) : ""}</p>${review ? '<div class="note">' + esc(note) + "</div>" : ""}</div><time>${esc(time)}</time></li>`,
      ];
    });
    $("eventCount").textContent =
      rows.length + " of " + events.length + " events";
    $("events").innerHTML = rows.length
      ? "<ol>" + rows.join("") + "</ol>"
      : '<div class="pad"><h2>No events to show</h2><p>' +
        (events.length
          ? "Try a different search or event type."
          : "Open an invoice to start the audit trail.") +
        "</p></div>";
  }
  $("search").oninput = filter;
  $("kind").onchange = filter;
  filter();
}
$("refresh").onclick = () => historyView().catch(error);

document
  .querySelectorAll("nav button")
  .forEach((b) => (b.onclick = () => (location.hash = b.dataset.view)));
window.onhashchange = () => route().catch(error);
route().catch(error);
