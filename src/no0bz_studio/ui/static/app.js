"use strict";
const $ = (s, r = document) => r.querySelector(s);
const api = async (url, opts) => {
  const r = await fetch(url, opts);
  let d = null; try { d = await r.json(); } catch (e) {}
  if (!r.ok) throw new Error((d && d.detail) ? (typeof d.detail === "string" ? d.detail : JSON.stringify(d.detail)) : `Fehler ${r.status}`);
  return d;
};
const post = (url, body) => api(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") e.className = v; else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) e.setAttribute(k, v === true ? "" : v);
  }
  for (const k of kids.flat()) if (k != null) e.append(k.nodeType ? k : document.createTextNode(String(k)));
  return e;
}
function toast(msg, bad) { const t = $("#toast"); t.textContent = msg; t.style.background = bad ? "#5a2023" : "#333"; t.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => t.hidden = true, 5000); }
const STATUS_DE = {unreviewed: "ungeprüft", approved: "freigegeben", rejected: "abgelehnt"};
const q = (o) => new URLSearchParams(o).toString();

const S = {info: null, workflows: [], refs: [], sel: [], results: []};

// ---- Tabs ----
document.querySelectorAll("#tabs button").forEach(b => b.onclick = () => showTab(b.dataset.tab));
function showTab(t) {
  document.querySelectorAll("#tabs button").forEach(b => b.classList.toggle("active", b.dataset.tab === t));
  document.querySelectorAll("main > section").forEach(s => s.hidden = s.id !== "tab-" + t);
  if (t === "gallery") loadGallery(); if (t === "system") loadSystem(); if (t === "refs") renderRefs(); if (t === "kartei") loadKartei();
}

// ---- Start ----
async function init() {
  try {
    S.info = await api("/api/status"); S.workflows = await api("/api/workflows"); S.refs = await api("/api/refs");
  } catch (e) { toast(e.message, true); return; }
  updateBadge();
  const eng = $("#engine"); Object.entries(S.info.engines).forEach(([k, v]) => eng.append(el("option", {value: k}, v)));
  $("#fmt").append(...S.info.formats.map(f => el("option", {value: f}, f)));
  $("#maxcount").textContent = S.info.max_count; $("#count").max = S.info.max_count;
  eng.onchange = fillWorkflows; $("#workflow").onchange = renderVars; fillWorkflows();
  $("#btn-preview").onclick = preview; $("#btn-generate").onclick = generate;
  $("#btn-reload").onclick = loadGallery; ["f-status", "f-project", "f-engine"].forEach(i => $("#" + i).onchange = renderGrid);
  $("#r-search").oninput = renderRefs; $("#r-cat").onchange = renderRefs; $("#r-group").onchange = renderRefs;
  $("#r-setgroup").onclick = () => { const n = $("#r-groupname").value.trim(); if (!n) return toast("Bitte einen Gruppennamen eingeben.", true); setGroup(n); };
  $("#r-cleargroup").onclick = () => setGroup(""); $("#r-clearsel").onclick = () => { S.picked.clear(); renderRefs(); }; $("#m-close").onclick = closeModal;
  $("#modal").onclick = e => { if (e.target.id === "modal") closeModal(); };
  document.addEventListener("keydown", e => { if (e.key === "Escape") closeModal(); });
  $("#u-dir").append(...S.info.upload_dirs.map((n, i) => el("option", {value: i}, n)));
  $("#u-go").onclick = uploadRefs; $("#k-search").oninput = renderKartei; $("#k-cat").onchange = renderKartei; $("#k-group").onchange = renderKartei;
  renderSel(); resumeJob(); setInterval(updateBadge, 15000);
}
async function updateBadge() {
  try { S.info = await api("/api/status"); } catch (e) {}
  const b = $("#badge"), c = S.info && S.info.comfy;
  if (c && c.ok) { b.textContent = `ComfyUI ${c.version} · ${c.gpu} · ${S.info.busy ? "beschäftigt" : "frei"}`; b.className = "badge ok"; }
  else { b.textContent = "ComfyUI nicht erreichbar"; b.className = "badge err"; }
}

// ---- Erzeugen ----
function fillWorkflows() {
  const eng = $("#engine").value, w = $("#workflow"); w.replaceChildren(el("option", {value: ""}, "automatisch (nach Anzahl Referenzen)"));
  S.workflows.filter(x => x.engine === eng).forEach(x => w.append(el("option", {value: x.id}, `${x.id} (${x.refs.max} Ref., ${x.mode})`)));
  renderVars();
}
function renderVars() {
  const wf = S.workflows.find(x => x.id === $("#workflow").value), box = $("#wfvars"); box.replaceChildren();
  if (!wf) return;
  box.append(el("p", {class: "muted small"}, wf.description));
  wf.vars.forEach(v => box.append(el("label", {}, v, el("input", {"data-var": v, value: wf.defaults[v] ?? ""}))));
  Object.keys(wf.defaults || {}).filter(k => !wf.vars.includes(k)).forEach(k => box.append(el("label", {}, k + " (Standard " + wf.defaults[k] + ")", el("input", {"data-var": k, value: wf.defaults[k]}))));
}
function addRef(r) {
  if (S.sel.some(x => x.id === r.id)) return toast("Schon ausgewählt.");
  S.sel.push({id: r.id, name: r.name, kade: r.kade, role: "character"}); renderSel(); toast(`„${r.name}“ hinzugefügt (Bild ${S.sel.length}).`);
}
function renderSel() {
  const box = $("#selrefs"); box.replaceChildren();
  if (!S.sel.length) { box.append(el("span", {class: "muted"}, "Noch keine Referenz. Im Tab „Referenzen“ auswählen.")); return; }
  S.sel.forEach((r, i) => {
    const role = el("select", {onchange: e => r.role = e.target.value}, S.info.roles.map(x => el("option", {value: x, selected: x === r.role}, x)));
    box.append(el("div", {class: "sel"},
      el("img", {src: "/api/ref-image?" + q({id: r.id})}),
      el("div", {class: "grow"}, el("b", {}, `Bild ${i + 1}: ${r.name}`), el("div", {}, role, " ",
        el("input", {placeholder: "Name (optional)", value: r.label || "", oninput: e => r.label = e.target.value}))),
      el("button", {onclick: () => { if (i > 0) { [S.sel[i - 1], S.sel[i]] = [S.sel[i], S.sel[i - 1]]; renderSel(); } }}, "↑"),
      el("button", {onclick: () => { S.sel.splice(i, 1); renderSel(); }}, "✕")));
  });
}
function body() {
  const vars = {}; document.querySelectorAll("#wfvars [data-var]").forEach(i => { if (i.value !== "") vars[i.dataset.var] = isNaN(i.value) ? i.value : Number(i.value); });
  const seed = $("#seed").value;
  return {scene: $("#scene").value, refs: S.sel.map(r => ({id: r.id, role: r.role, name: r.label || ""})), fmt: $("#fmt").value,
    quality: $("#quality").value, engine: $("#engine").value, workflow_id: $("#workflow").value || null, project: $("#project").value,
    name: $("#name").value, seed: seed === "" ? null : Number(seed), count: Number($("#count").value), vars,
    single_subject: $("#single").checked, realism: $("#realism").checked, raw_prompt: $("#rawprompt").checked, kade_mode: $("#kade").checked};
}
async function preview() {
  const box = $("#preview"); box.replaceChildren();
  try {
    const d = await post("/api/preview", body());
    box.append(el("div", {class: "box"}, d.prompt), el("p", {class: "muted small"}, `Workflow ${d.workflow} · ${d.n_refs_needed} Referenz(en)` + (d.size[0] ? ` · ${d.size[0]}×${d.size[1]}` : " · Größe folgt der ersten Referenz")));
    d.warnings.forEach(w => box.append(el("p", {class: "warn"}, "⚠ " + w))); d.tips.forEach(w => box.append(el("p", {class: "warn"}, "💡 " + w)));
  } catch (e) { box.append(el("p", {class: "err"}, e.message)); }
}
async function generate() {
  try { await post("/api/generate", body()); toast("Auftrag gestartet."); pollJob(); } catch (e) { toast(e.message, true); }
}
let jobTimer = null;
function resumeJob() { api("/api/job").then(j => { if (j.state === "running") pollJob(); else renderJob(j); }).catch(() => {}); }
function pollJob() { clearInterval(jobTimer); const tick = async () => { const j = await api("/api/job"); renderJob(j); if (j.state !== "running") { clearInterval(jobTimer); updateBadge(); } }; tick(); jobTimer = setInterval(tick, 2000); }
function renderJob(j) {
  const box = $("#job"); box.replaceChildren(); $("#btn-generate").disabled = j.state === "running";
  if (j.state === "idle") return;
  const s = j.summary || {};
  box.append(el("p", {}, j.state === "running" ? `⏳ läuft … ${j.elapsed} s · ${j.results.length}/${s.count} fertig (${s.workflow})` : j.state === "done" ? `✔ fertig nach ${j.elapsed} s (${s.workflow})` : "✖ Fehler"));
  if (j.error) box.append(el("p", {class: "err"}, j.error));
  const th = el("div", {class: "thumbs"});
  j.results.forEach(r => th.append(el("img", {src: "/api/result-image?" + q({path: r.path, thumb_: 1}), title: "Zur Prüfung öffnen", onclick: () => openDetail(r.path)})));
  box.append(th);
  if (j.results.length) box.append(el("p", {class: "muted small"}, "Neue Bilder sind „ungeprüft“. Freigabe oder Ablehnung erfolgt in der Galerie durch dich."));
}

// ---- Referenzen ----
S.picked = new Set();
function renderRefs() {
  const term = $("#r-search").value.toLowerCase(), g = $("#refgrid"); g.replaceChildren();
  const fill = (id, vals) => { const sel = $("#" + id), cur = sel.value; sel.replaceChildren(el("option", {value: ""}, "alle"), ...[...new Set(vals)].filter(Boolean).sort().map(v => el("option", {value: v}, v))); sel.value = cur; };
  fill("r-cat", S.refs.map(r => r.category)); fill("r-group", S.refs.filter(r => !$("#r-cat").value || r.category === $("#r-cat").value).map(r => r.group));
  $("#r-grouplist").replaceChildren(...[...new Set(S.refs.map(r => r.group))].filter(Boolean).sort().map(v => el("option", {value: v})));
  const cat = $("#r-cat").value, grp = $("#r-group").value;
  const list = S.refs.filter(r => (!cat || r.category === cat) && (!grp || r.group === grp) && (r.name + " " + r.file + " " + r.label + " " + r.group).toLowerCase().includes(term));
  $("#rcount").textContent = `${list.length} von ${S.refs.length}`;
  if (!S.refs.length) g.append(el("p", {class: "muted"}, "Keine Referenzordner konfiguriert: in config/local.toml unter [paths] reference_dirs / kade_dirs eintragen."));
  list.slice(0, 400).forEach(r => g.append(el("div", {class: "card"},
    el("label", {class: "pick", title: "Für Gruppen-Zuordnung auswählen"}, el("input", {type: "checkbox", checked: S.picked.has(r.id), onchange: e => { e.target.checked ? S.picked.add(r.id) : S.picked.delete(r.id); updateBulk(); }})),
    el("img", {loading: "lazy", src: "/api/ref-image?" + q({id: r.id}), onclick: () => openRef(r)}),
    el("div", {class: "meta"}, el("b", {title: r.name}, r.name), el("span", {class: "muted"}, r.label), el("br"),
      el("span", {class: "tag"}, r.category), r.group ? el("span", {class: "tag approved"}, r.group) : null, r.kade ? el("span", {class: "tag approved"}, "Kade (freigegeben)") : null,
      el("button", {onclick: () => addRef(r)}, "Zur Szene")))));
  updateBulk();
}
function updateBulk() { $("#r-bulk").hidden = !S.picked.size; $("#r-nsel").textContent = S.picked.size; }
async function setGroup(group) {
  try { const r = await post("/api/refs-group", {ids: [...S.picked], group}); toast(group ? `${r.n} Bild(er) → Gruppe „${r.group}“.` : `Gruppe bei ${r.n} Bild(ern) entfernt.`); S.picked.clear(); S.refs = await api("/api/refs"); renderRefs(); } catch (e) { toast(e.message, true); }
}

async function uploadRefs() {
  const files = [...$("#u-files").files], folder = $("#u-folder").value.trim();
  if (!folder) return toast("Bitte einen Ordner-/Namen angeben.", true);
  if (!files.length) return toast("Keine Bilder gewählt.", true);
  let ok = 0, last = "";
  for (const f of files) {
    try {
      const r = await api("/api/upload?" + q({dir_index: $("#u-dir").value, folder, filename: f.name}), {method: "POST", headers: {"Content-Type": "application/octet-stream"}, body: f});
      ok++; last = r.folder;
    } catch (e) { toast(f.name + ": " + e.message, true); }
  }
  if (ok) { toast(`${ok} von ${files.length} Bild(ern) in „${last}“ abgelegt.`); $("#u-files").value = ""; S.refs = await api("/api/refs"); renderRefs(); }
}
const folderLabel = f => f.replaceAll("-", " ");

// ---- Kartei / Charakterkarten ----
const CARD_LABELS = [["display_name", "Name"], ["group", "Gruppe (z. B. Instrumente)"], ["category", "Kategorie (verschiebt den Ordner)"], ["role", "Rolle / Funktion"], ["age", "Alter"],
  ["description", "Beschreibung"], ["appearance", "Aussehen"], ["outfit", "Outfit"], ["traits", "Besonderheiten"], ["tags", "Tags (Komma)"], ["notes", "Notizen"]];
const INFO_LABELS = [["title", "Anzeigename"], ["group", "Gruppe (nur dieses Bild)"], ["model", "Modell"], ["lora", "LoRA(s)"], ["duration_s", "Dauer (s)"], ["seed", "Seed"], ["source", "Quelle"], ["created", "Erstellt"], ["prompt", "Prompt"], ["notes", "Notizen zum Bild"]];
S.cards = [];
async function loadKartei() {
  try { S.cards = await api("/api/cards"); } catch (e) { return toast(e.message, true); }
  const sel = $("#k-cat"), cur = sel.value; sel.replaceChildren(el("option", {value: ""}, "alle"), ...[...new Set(S.cards.flatMap(c => Object.keys(c.by_category)))].sort().map(v => el("option", {value: v}, v))); sel.value = cur;
  renderKartei();
}
function renderKartei() {
  const t = $("#k-search").value.toLowerCase(), cat = $("#k-cat").value, g = $("#kgrid"); g.replaceChildren();
  const grp = $("#k-group").value;
  const sg = $("#k-group"); const gcur = sg.value; sg.replaceChildren(el("option", {value: ""}, "alle"), ...[...new Set(S.cards.flatMap(c => c.groups))].sort().map(v => el("option", {value: v}, v))); sg.value = gcur;
  const list = S.cards.filter(c => (!cat || cat in c.by_category) && (!grp || c.groups.includes(grp)) && (c.title + " " + c.role + " " + c.tags).toLowerCase().includes(t));
  $("#kcount").textContent = `${list.length} von ${S.cards.length}`;
  if (!S.cards.length) g.append(el("p", {class: "muted"}, "Noch keine Karten. Lade im Tab „Referenzen“ Bilder in einen Ordner hoch – jeder Ordner bekommt automatisch eine Karte."));
  if (grp) {  // Gruppen-Ansicht: ein Kachel je Bild der Gruppe (auch aus mehreren Ordnern)
    const tiles = list.flatMap(c => (c.group_images[grp] || []).map(im => ({c, im})));
    $("#kcount").textContent = `${tiles.length} Bild(er) in „${grp}“`;
    tiles.forEach(({c, im}) => g.append(el("div", {class: "kcard", onclick: () => openCard(c.key, im.name)},
      el("img", {loading: "lazy", src: "/api/card-image?" + q({key: c.key, filename: im.name})}),
      el("div", {class: "meta"}, el("h3", {}, im.title), el("div", {class: "muted small"}, c.title), el("span", {class: "tag approved"}, grp), el("span", {class: "tag"}, c.category)))));
    return;
  }
  list.forEach(c => { const bc = cat ? c.by_category[cat] : null, shown = bc ? bc.main_image : c.main_image;
    g.append(el("div", {class: "kcard", onclick: () => openCard(c.key, bc ? shown : undefined)},
    el("img", {loading: "lazy", src: "/api/card-image?" + q({key: c.key, filename: shown})}),
    el("div", {class: "meta"}, el("h3", {}, c.title), el("div", {class: "muted small"}, c.role || "–"),
      Object.entries(c.by_category).map(([k, v]) => el("span", {class: "tag"}, `${k} · ${v.n}`)), c.groups.map(gn => el("span", {class: "tag approved"}, gn)), c.has_card ? null : el("span", {class: "tag unreviewed"}, "Karte leer"))));});
}
function openRef(r) {
  const [idx, rel] = r.id.split("/", 2).length && [r.id.slice(0, r.id.indexOf("/")), r.id.slice(r.id.indexOf("/") + 1)];
  const parts = rel.split("/");
  if (parts.length === 2) openCard(idx + "/" + parts[0], parts[1]); else window.open("/api/ref-image?" + q({id: r.id, thumb_: 0}));
}
async function openCard(key, focus) {
  let d; try { d = await api("/api/card?" + q({key})); } catch (e) { return toast(e.message, true); }
  const body = $("#m-body"); body.replaceChildren();
  let cur = focus || d.fields.main_image, edit = false;
  const draw = () => {
    body.replaceChildren();
    const img = d.images.find(i => i.name === cur) || d.images[0]; cur = img.name;
    const strip = el("div", {class: "strip"}, d.images.map(i => el("img", {class: i.name === cur ? "on" : "", title: i.name + " · " + i.info.category, src: "/api/card-image?" + q({key, filename: i.name}), onclick: () => { cur = i.name; draw(); }})));
    const left = el("div", {}, el("img", {class: "main", src: "/api/card-image?" + q({key, filename: cur, thumb_: 0}), onclick: () => window.open("/api/card-image?" + q({key, filename: cur, thumb_: 0}))}), strip);
    left.append(el("p", {class: "muted small"}, cur + (cur === d.fields.main_image ? " · Hauptbild" : "")));
    const quick = el("select", {onchange: async e => { const c = e.target.value; if (!c || c === d.fields.category) return;
      if (!confirm(`Bild „${cur}“ nach Kategorie „${c}“ verschieben? (Datei samt Begleitinfos wird in den Ordner dieser Kategorie gelegt)`)) { draw(); return; }
      try { const r = await api("/api/card-image-category", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({key, filename: cur, category: c})}); toast(`Verschoben nach ${c}.`); await loadKartei(); S.refs = await api("/api/refs"); renderRefs(); openCard(r.moved_to, r.file); } catch (er) { toast(er.message, true); draw(); } }},
      d.categories.map(c => el("option", {value: c, selected: c === d.fields.category}, c)));
    left.append(el("label", {style: "margin-top:8px"}, "Kategorie dieses Bildes (verschiebt das Bild)", quick));
    // Karte
    const right = el("div", {});
    right.append(el("div", {class: "row"}, el("h2", {style: "margin:0;font-size:22px"}, d.fields.display_name), el("button", {onclick: () => { edit = !edit; draw(); }}, edit ? "Abbrechen" : "Karte bearbeiten")));
    if (!edit) {
      const dl = el("dl", {class: "facts"});
      CARD_LABELS.slice(1).forEach(([k, l]) => dl.append(el("dt", {}, l), el("dd", {}, d.fields[k] || "–")));
      right.append(dl);
    } else {
      const form = el("div", {class: "form"}), inputs = {};
      CARD_LABELS.forEach(([k, l]) => {
        const wide = ["description", "appearance", "outfit", "traits", "notes"].includes(k);
        const inp = k === "category" ? el("select", {}, d.categories.map(c => el("option", {value: c, selected: c === d.fields.category}, c)))
          : wide ? el("textarea", {rows: 3}, d.fields[k] || "") : el("input", {value: d.fields[k] || ""});
        inputs[k] = inp; form.append(el("label", {class: wide ? "wide" : ""}, l, inp));
      });
      right.append(form, el("div", {class: "row"}, el("button", {class: "primary", onclick: async () => {
        const fields = Object.fromEntries(Object.entries(inputs).map(([k, v]) => [k, v.value])), newCat = fields.category; delete fields.category;
        try {
          let k2 = key;
          if (newCat !== d.fields.category) { const r = await api("/api/card-category", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({key, category: newCat})}); k2 = r.key; }
          const res = await api("/api/card", {method: "PUT", headers: {"Content-Type": "application/json"}, body: JSON.stringify({key: k2, fields})});
          toast(k2 !== key ? `Ordner nach ${newCat} verschoben, Karte gespeichert.` : "Karte gespeichert."); await loadKartei(); S.refs = await api("/api/refs"); renderRefs(); openCard(k2, cur);
        } catch (e) { toast(e.message, true); }
      }}, "Speichern")));
    }
    // Bild-Infos
    right.append(el("div", {class: "sep"}), el("h2", {}, "Erstellung dieses Bildes"));
    const dl2 = el("dl", {class: "facts"});
    INFO_LABELS.forEach(([k, l]) => { const v = img.info[k]; dl2.append(el("dt", {}, l), el("dd", {}, v == null || v === "" ? "–" : String(v))); });
    if (img.info.all_models) dl2.append(el("dt", {}, "Alle Modelle"), el("dd", {}, img.info.all_models.join("\n")));
    right.append(dl2);
    const f = {}, form2 = el("div", {class: "form"});
    INFO_LABELS.forEach(([k, l]) => { const wide = k === "prompt" || k === "notes"; const inp = wide ? el("textarea", {rows: 2}, img.manual[k] ?? "") : el("input", {value: img.manual[k] ?? "", placeholder: img.auto[k] != null ? "auto: " + String(img.auto[k]).slice(0, 40) : ""}); f[k] = inp; form2.append(el("label", {class: wide ? "wide" : ""}, l + " (eigener Eintrag)", inp)); });
    right.append(el("details", {}, el("summary", {}, "Angaben zum Bild eintragen / korrigieren"), form2,
      el("div", {class: "row"}, el("button", {class: "primary", onclick: async () => {
        const fields = Object.fromEntries(Object.entries(f).map(([k, v]) => [k, v.value]));
        try { d = await api("/api/card-image-info", {method: "PUT", headers: {"Content-Type": "application/json"}, body: JSON.stringify({key, filename: cur, fields})}); toast("Bildinfos gespeichert."); draw(); } catch (e) { toast(e.message, true); }
      }}, "Bildinfos speichern"), el("button", {onclick: async () => {
        try { d = await api("/api/card", {method: "PUT", headers: {"Content-Type": "application/json"}, body: JSON.stringify({key, fields: {main_image: cur}})}); toast("Hauptbild gesetzt."); loadKartei(); draw(); } catch (e) { toast(e.message, true); }
      }}, "Als Hauptbild"))));
    const post_ = (url, b) => api(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(b)});
    const done = async (msg, close) => { toast(msg); await loadKartei(); S.refs = await api("/api/refs"); renderRefs(); if (close) closeModal(); else openCard(key, undefined); };
    const folders = [...new Set(S.cards.filter(c => c.key.split("/")[0] === key.split("/")[0]).map(c => c.folder))];
    const newFolder = el("input", {placeholder: "oder neuer Ordnername (z. B. Jessy Fraser)"});
    const target = el("select", {}, el("option", {value: ""}, "– Ordner wählen –"), folders.filter(f => f !== d.folder).map(f => el("option", {value: f}, f)));
    right.append(el("div", {class: "sep"}), el("details", {}, el("summary", {}, "Bild verwalten (Fehler korrigieren)"),
      el("div", {class: "row"}, el("button", {onclick: async () => { const n = prompt("Neuer Dateiname (ohne Endung):", cur.replace(/\.[^.]+$/, "")); if (!n) return; try { await post_("/api/card-image-rename", {key, filename: cur, new_name: n}); cur = null; await done("Umbenannt."); } catch (e) { toast(e.message, true); } }}, "Datei umbenennen")),
      el("div", {class: "row"}, el("label", {}, "In anderen Ordner verschieben", target), el("label", {}, "Neuer Ordner", newFolder), el("button", {onclick: async () => {
        const t = newFolder.value.trim() || target.value; if (!t) return toast("Bitte Zielordner wählen oder neuen Namen eingeben.", true);
        try { await post_("/api/card-image-move", {key, filename: cur, target_folder: t}); await done(`Verschoben nach „${t}“.`, d.images.length === 1); } catch (e) { toast(e.message, true); } }}, "Verschieben")),
      el("div", {class: "row"}, el("button", {class: "bad", onclick: async () => {
        if (!confirm(`„${cur}“ in den Papierkorb legen? (Datei wird nach _papierkorb verschoben, nicht endgültig gelöscht)`)) return;
        try { await post_("/api/card-image-trash", {key, filename: cur}); await done("In den Papierkorb gelegt.", d.images.length === 1); } catch (e) { toast(e.message, true); } }}, "Bild in den Papierkorb")),
      el("div", {class: "row"}, el("button", {onclick: async () => { const n = prompt("Neuer Ordnername (Leerzeichen werden zu Bindestrichen):", d.folder.replaceAll("-", " ")); if (!n) return;
        try { await post_("/api/card-rename", {key, new_name: n}); await done("Ordner umbenannt.", true); } catch (e) { toast(e.message, true); } }}, "Ordner/Karte umbenennen"))));
    body.append(el("div", {class: "kdetail"}, left, right));
  };
  draw(); $("#modal").hidden = false;
}

// ---- Galerie ----
async function loadGallery() {
  try { S.results = await api("/api/results"); } catch (e) { return toast(e.message, true); }
  const fill = (id, vals) => { const s = $("#" + id), cur = s.value; s.replaceChildren(el("option", {value: ""}, "alle"), ...[...new Set(vals)].filter(Boolean).sort().map(v => el("option", {value: v}, v))); s.value = cur; };
  fill("f-project", S.results.map(r => r.project)); fill("f-engine", S.results.map(r => r.engine)); renderGrid();
}
function simTag(v) { if (v == null) return null; const k = v >= .5 ? "passt" : v >= .35 ? "unsicher" : "weicht"; return el("span", {class: "tag " + k}, "Gesicht " + v.toFixed(2)); }
function renderGrid() {
  const st = $("#f-status").value, pr = $("#f-project").value, en = $("#f-engine").value, g = $("#grid"); g.replaceChildren();
  const list = S.results.filter(r => (!st || r.status === st) && (!pr || r.project === pr) && (!en || r.engine === en));
  $("#gcount").textContent = `${list.length} von ${S.results.length}`;
  list.slice(0, 300).forEach(r => g.append(el("div", {class: "card", onclick: () => openDetail(r.path)},
    el("img", {loading: "lazy", src: "/api/result-image?" + q({path: r.path, thumb_: 1})}),
    el("div", {class: "meta"}, el("b", {title: r.name}, r.name), el("span", {class: "tag " + r.status}, STATUS_DE[r.status]), simTag(r.qc_similarity),
      el("br"), el("span", {class: "muted"}, `${r.engine || "?"} · ${r.format || ""}`)))));
}
function closeModal() { $("#modal").hidden = true; }
async function openDetail(path) {
  let d; try { d = await api("/api/result?" + q({path})); } catch (e) { return toast(e.message, true); }
  const m = d.meta || {}, rev = d.review || {}, body = $("#m-body"); body.replaceChildren();
  const note = el("textarea", {rows: 3, placeholder: "Notiz (optional)"}, d.note || "");
  const setStatus = async st => { try { await post("/api/review", {path, status: st, note: note.value}); toast("Gespeichert: " + STATUS_DE[st]); await loadGallery(); openDetail(path); } catch (e) { toast(e.message, true); } };
  const anyFace = el("input", {type: "checkbox"});
  const qcRef = el("select", {}, el("option", {value: ""}, "Charakter-Referenzen aus dem Sidecar"), S.refs.map(r => el("option", {value: r.id}, (r.kade ? "★ " : "") + r.name)));
  const runQc = async () => { try { toast("Gesichtsmetrik läuft … (erster Aufruf lädt das Modell)"); await post("/api/qc", {path, any_face: anyFace.checked, ref_ids: qcRef.value ? [qcRef.value] : []}); await loadGallery(); openDetail(path); } catch (e) { toast(e.message, true); } };
  const promoDir = el("select", {}, S.info.ref_dir_names.map((n, i) => el("option", {value: i}, n)));
  const promote = async () => { try { const r = await post("/api/promote", {path, dir_index: Number(promoDir.value)}); S.refs = await api("/api/refs"); toast("Kopiert nach " + r.saved); } catch (e) { toast(e.message, true); } };
  const qc = rev.qc_face, qcBox = el("div");
  if (qc) {
    qcBox.append(el("p", {}, "Mittel: ", simTag(qc.mean_similarity), " ", el("b", {}, qc.verdict || ""), ` · ${qc.faces_in_generated} Gesicht(er), größtes ${qc.largest_face_px} px`));
    if (qc.hint) qcBox.append(el("p", {class: "warn"}, "⚠ " + qc.hint));
    qc.references.forEach(r => qcBox.append(el("div", {class: "small"}, simTag(r.similarity) || "kein Gesicht", " ", r.reference.split("/").pop(), " – ", r.verdict)));
    qcBox.append(el("p", {class: "muted small"}, "Nur ein Hinweis (Schwellen: ≥0,50 passt, 0,35–0,50 unsicher, <0,35 weicht ab). Die Entscheidung triffst du."));
  }
  body.append(el("div", {class: "detail"},
    el("div", {}, el("img", {class: "big", src: "/api/result-image?" + q({path})})),
    el("div", {},
      el("h2", {}, d.name), el("p", {}, el("span", {class: "tag " + d.status}, STATUS_DE[d.status]), ` ${d.engine || ""} · ${d.workflow || ""} · ${d.format || ""} · Seed ${d.seed ?? "?"}`),
      el("div", {class: "row"}, el("button", {class: "ok", onclick: () => setStatus("approved")}, "Freigeben"), el("button", {class: "bad", onclick: () => setStatus("rejected")}, "Ablehnen"),
        el("button", {onclick: () => setStatus("unreviewed")}, "Zurück auf ungeprüft")), note,
      el("h2", {}, "Gesichtsmetrik"), qcBox,
      el("div", {class: "row"}, el("label", {}, "Vergleich mit", qcRef), el("button", {onclick: runQc}, qc ? "Neu messen" : "Messen"), el("label", {class: "check"}, anyFace, "bestes Gesicht (Mehrpersonen-Szene)")),
      el("div", {class: "row"}, el("label", {}, "Als Referenz ablegen in", promoDir), el("button", {onclick: promote}, "Kopieren")),
      (d.warnings || []).map(w => el("p", {class: "warn"}, "⚠ " + w)),
      el("h2", {}, "Prompt"), el("div", {class: "box"}, m.prompt || ""),
      el("h2", {}, "Referenzen"), el("table", {}, (m.references || []).map((r, i) => el("tr", {}, el("td", {}, "Bild " + (i + 1)), el("td", {}, r.role), el("td", {}, (r.file || "").split("/").pop())))),
      el("p", {class: "muted small"}, "Bild-Datei und Sidecar-JSON bleiben unverändert; Freigabe und Messwerte stehen in der .review.json neben dem Bild."))));
  $("#modal").hidden = false;
}

// ---- System ----
async function loadSystem() {
  const box = $("#sys"); box.replaceChildren(); await updateBadge();
  const c = S.info.comfy;
  box.append(el("div", {class: "panel"}, el("h2", {}, "ComfyUI"), c.ok ? el("p", {}, `Version ${c.version} · ${c.gpu} · VRAM frei ${c.vram_free_mib} MiB · ${S.info.comfy_url}`) : el("p", {class: "err"}, c.error),
    el("p", {class: "muted small"}, "Die Oberfläche startet oder ändert ComfyUI nicht.")));
  let nodes = {ok: false, workflows: []}; try { nodes = await api("/api/nodes"); } catch (e) {}
  const miss = Object.fromEntries((nodes.workflows || []).map(w => [w.id, w.missing]));
  box.append(el("div", {class: "panel", style: "margin-top:12px"}, el("h2", {}, "Workflows"), el("table", {},
    el("tr", {}, ["ID", "Engine", "Modus", "Refs", "getestet", "Nodes"].map(h => el("th", {}, h))),
    S.workflows.map(w => el("tr", {}, el("td", {}, w.id), el("td", {}, w.engine), el("td", {}, w.mode), el("td", {}, w.refs.max), el("td", {}, w.tested || ""),
      el("td", {}, !nodes.ok ? "?" : (miss[w.id] || []).length ? el("span", {class: "err"}, "fehlt: " + miss[w.id].join(", ")) : el("span", {class: "okc"}, "ok")))))));
}
init();
