if (["#case", "#lab", "#audit"].includes(location.hash))
  location.replace("workspace.html" + location.hash);
const output = document.querySelector("#runs");
fetch("results.json")
  .then((r) => r.json())
  .then((d) => {
    const pct = (x) => (x * 100).toFixed(1) + "%";
    const get = (name) => d.runs.find((r) => r.name === name);
    document.querySelector("#size").textContent = d.test + " test cases";
    output.replaceChildren();
    for (const r of d.runs) {
      const row = document.createElement("div"),
        label = document.createElement("span"),
        bar = document.createElement("i"),
        num = document.createElement("b");
      label.textContent = r.name;
      bar.style.width = pct(r.f1);
      num.textContent = pct(r.f1);
      row.append(label, bar, num);
      output.append(row);
    }
    if (get("LoRA") && get("Base LLM") && get("Logistic regression"))
      document.querySelector("#finding").textContent =
        "LoRA scored " +
        pct(get("LoRA").f1) +
        " macro F1 against " +
        pct(get("Base LLM").f1) +
        " for the base model. Logistic regression reached " +
        pct(get("Logistic regression").f1) +
        ". Inspect individual errors before choosing a model.";
  })
  .catch(() => (output.textContent = "Experiment report unavailable."));
const slider = document.getElementById("units");
const presets = document.querySelectorAll("[data-units]");
function reconcile() {
  const q = Number(slider.value);
  const signed = (n) => (n > 0 ? "+" + n : String(n));
  document.getElementById("unitsValue").textContent = q;
  document.getElementById("orderDiff").textContent = signed(q - 100) + " units";
  document.getElementById("receiptDiff").textContent =
    signed(q - 90) + " units";
  document.getElementById("netDiff").textContent = (
    (q - 100) *
    100
  ).toLocaleString("en-IE", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 0,
    signDisplay: "exceptZero",
  });
  document.getElementById("explain").textContent =
    q > 100
      ? "Both checks flag excess units. Confirm the order and delivery."
      : q > 90
        ? "Within the order, but " +
          (q - 90) +
          " billed " +
          (q === 91 ? "unit has" : "units have") +
          " no receipt."
        : "No excess units. Confirm any remaining delivery separately.";
  presets.forEach((b) =>
    b.setAttribute("aria-pressed", String(Number(b.dataset.units) === q)),
  );
}
slider.oninput = reconcile;
presets.forEach(
  (b) =>
    (b.onclick = () => {
      slider.value = b.dataset.units;
      reconcile();
    }),
);
reconcile();
const menu = document.querySelector("#menu"),
  links = document.querySelector("#links");
function toggle(open) {
  menu.setAttribute("aria-expanded", String(open));
  links.classList.toggle("open", open);
  menu.textContent = open ? "Close" : "Menu";
}
menu.onclick = () => toggle(!links.classList.contains("open"));
links.onclick = () => toggle(false);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && links.classList.contains("open")) {
    toggle(false);
    menu.focus();
  }
});
