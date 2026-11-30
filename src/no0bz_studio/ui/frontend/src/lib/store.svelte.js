// Gemeinsamer Zustand: Daten vom Server, Formular „Erzeugen“, Filter, Auftrag.
import { SvelteSet } from "svelte/reactivity";
import { api, post } from "./api.js";
import { fail, toast } from "./ui.svelte.js";

class Store {
  ready = $state(false);
  bootError = $state("");
  online = $state(true);
  info = $state.raw(null);
  workflows = $state.raw([]);
  refs = $state.raw([]);
  cards = $state.raw([]);
  cardsLoaded = $state(false);
  results = $state.raw([]);
  resultsLoaded = $state(false);
  /** Reihenfolge zum Blaettern, so wie das Raster beim Oeffnen aussah. */
  sequence = $state.raw([]);
  job = $state.raw({ state: "idle" });
  starting = $state(false);
  qcBusy = $state("");
}
export const store = new Store();

export const picked = new SvelteSet();
export const galleryFilter = $state({ status: "", project: "", engine: "" });
export const cardFilter = $state({ category: "", group: "", term: "" });
export const refFilter = $state({ category: "", group: "", term: "" });

export const form = $state({
  refs: [], // { id, name, role, label }
  scene: "",
  kade: false,
  raw: false,
  single: false,
  realism: false,
  engine: "",
  workflow: "",
  fmt: "",
  quality: "standard",
  count: 1,
  seed: null,
  project: "default",
  name: "scene",
  vars: {},
});

export async function boot() {
  store.bootError = "";
  try {
    const [info, workflows, refs] = await Promise.all([api("/api/status"), api("/api/workflows"), api("/api/refs")]);
    Object.assign(store, { info, workflows, refs });
    form.engine ||= Object.keys(info.engines)[0];
    form.fmt ||= info.formats[0];
    store.ready = true;
    watchJob();
  } catch (e) {
    store.bootError = e.message;
  }
}

export async function refreshStatus() {
  try {
    store.info = await api("/api/status");
    store.online = true;
    // Auftrag aus einem anderen Fenster uebernehmen
    if (store.info.busy && store.job.state !== "running") watchJob();
  } catch {
    store.online = false;
  }
}

export async function loadRefs() {
  store.refs = await api("/api/refs");
  const ids = new Set(store.refs.map((r) => r.id));
  for (const id of [...picked]) if (!ids.has(id)) picked.delete(id);
}
export async function loadCards() {
  store.cards = await api("/api/cards");
  store.cardsLoaded = true;
}
export async function loadResults() {
  store.results = await api("/api/results");
  store.resultsLoaded = true;
}
/** Nach Aenderungen an Referenzdateien. Ein Ladefehler aendert nichts am Erfolg der Aktion. */
export async function reloadLibrary() {
  try {
    await Promise.all([loadCards(), loadRefs()]);
  } catch (e) {
    fail(e);
  }
}

// --- Erzeugen ---
export function addRef(r) {
  if (form.refs.some((x) => x.id === r.id)) return toast(`„${r.name}“ ist schon in der Szene.`);
  form.refs.push({ id: r.id, name: r.name, role: "character", label: "" });
  toast(`„${r.name}“ hinzugefügt (Bild ${form.refs.length}).`);
}

export function requestBody() {
  const vars = {};
  for (const [k, v] of Object.entries(form.vars)) {
    if (v !== "" && v != null) vars[k] = isNaN(v) ? v : Number(v);
  }
  return {
    scene: form.scene,
    refs: form.refs.map((r) => ({ id: r.id, role: r.role, name: r.label })),
    fmt: form.fmt,
    quality: form.quality,
    engine: form.engine,
    workflow_id: form.workflow || null,
    project: form.project,
    name: form.name,
    seed: form.seed ?? null,
    count: form.count,
    vars,
    single_subject: form.single,
    realism: form.realism,
    raw_prompt: form.raw,
    kade_mode: form.kade,
  };
}

/** Genau ein Auftrag pro Klick; keine Wiederholung. */
export async function generate() {
  if (store.starting || store.job.state === "running") return;
  store.starting = true;
  try {
    await post("/api/generate", requestBody());
    toast("Auftrag gestartet.");
    store.job = { state: "running", elapsed: 0, results: [], summary: { count: form.count } };
    await watchJob();
  } catch (e) {
    fail(e);
  } finally {
    store.starting = false;
  }
}

let jobTimer;
/** Fragt nur den Stand ab. Endet, sobald der Auftrag nicht mehr laeuft. */
export async function watchJob() {
  clearTimeout(jobTimer);
  const wasRunning = store.job.state === "running";
  try {
    const job = await api("/api/job");
    store.job = job;
    if (job.state === "running") jobTimer = setTimeout(watchJob, 2000);
    else if (wasRunning) {
      refreshStatus();
      if (job.state === "error") toast("Auftrag fehlgeschlagen. Details unter Erzeugen.", true);
      else if (job.state === "done") toast("Auftrag fertig.");
      else toast("Der Auftrag ist nicht mehr bekannt (Studio-Server neu gestartet?).", true);
      if (store.resultsLoaded) loadResults().catch(fail);
    }
  } catch {
    if (wasRunning) jobTimer = setTimeout(watchJob, 4000);
  }
}
