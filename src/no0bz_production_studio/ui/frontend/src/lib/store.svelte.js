// Gemeinsamer Zustand: Daten vom Server, Formular „Erzeugen“, Filter, Auftrag.
import { SvelteSet } from "svelte/reactivity";
import { api, post } from "./api.js";
import { CATEGORIES, images, usable } from "./labels.js";
import { pickSize } from "./sizes.js";
import { ask, fail, toast } from "./ui.svelte.js";

class Store {
  ready = $state(false);
  bootError = $state("");
  online = $state(true);
  info = $state.raw(null);
  workflows = $state.raw([]);
  /** Seitenverhaeltnisse und Groessen; limits = null: keine freie Groesse moeglich (alter Server). */
  formats = $state.raw({ ratios: [], limits: null });
  refs = $state.raw([]);
  cards = $state.raw([]);
  cardsLoaded = $state(false);
  results = $state.raw([]);
  resultsLoaded = $state(false);
  /** Gespeicherte Pfade oder Ports gelten erst nach einem Neustart. */
  restartNeeded = $state(false);
  /** Reihenfolge zum Blaettern, so wie das Raster beim Oeffnen aussah. */
  sequence = $state.raw([]);
  job = $state.raw({ state: "idle" });
  queue = $state.raw({ paused: false, max: 20, queued: [], history: [] });
  queueBusy = $state(false);
  /** ID des Auftrags, dessen Abbruch angefordert ist */
  cancelling = $state("");
  starting = $state(false);
  qcBusy = $state("");
}
export const store = new Store();

export const picked = new SvelteSet();
/** Ausgewaehlte Karten der Kartei */
export const chosenCards = new SvelteSet();
/** Ausgewaehlte Ergebnisse der Galerie (Export, Vergleich) */
export const chosen = new SvelteSet();
export const galleryFilter = $state({ status: "", project: "", engine: "" });
export const cardFilter = $state({ category: "", group: "", term: "" });
export const refFilter = $state({ category: "", group: "", term: "" });

export const form = $state({
  refs: [], // { id, name, role, label }
  scene: "",
  raw: false,
  single: false,
  realism: false,
  nsfw: false,
  test: false, // Testmodus: derselbe Auftrag mit mehreren Modellen
  testPick: [],
  engine: "",
  workflow: "",
  fmt: "",
  quality: "standard", // Groessen-ID oder "custom"
  width: 1280,
  height: 720,
  count: 1,
  seed: null,
  project: "default",
  name: "scene",
  vars: {},
  loras: [], // { file, enabled, strength } frei waehlbare LoRAs (nur Workflows mit lora_slot)
  commercial: false,
  promptAssist: null, // zuletzt uebernommener Vorschlag des Prompt-Helfers (fuers Protokoll; der Server prueft, ob der Text noch stimmt)
  poseSource: null, // { id, name } Foto, aus dem das Studio die Pose-Map fuer Pose-Workflows (needs: pose_map) erzeugt
});

export async function boot() {
  store.bootError = "";
  try {
    const [info, workflows, refs, formats] = await Promise.all([
      api("/api/status"), api("/api/workflows"), api("/api/refs"),
      api("/api/formats").catch((e) => { if (e.status !== 404) throw e; return null; }),
    ]);
    // Ein noch nicht neu gestarteter Server kennt /api/formats nicht: dann die bisherige Auswahl anbieten.
    store.info = info;
    store.formats = formats || {
      ratios: info.formats.map((id) => ({ id, label: id, sizes: [{ id: "standard", label: "Standard" }, { id: "hd", label: "HD" }] })),
      limits: null,
    };
    Object.assign(store, { info, workflows, refs });
    form.engine ||= Object.keys(info.engines)[0];
    setRatio(form.fmt || store.formats.ratios[0]?.id);
    store.ready = true;
    watch();
  } catch (e) {
    store.bootError = e.message;
  }
}

/** Seitenverhaeltnis waehlen; die Groesse bleibt, wenn es sie dort auch gibt. */
export function setRatio(id) {
  const ratio = store.formats.ratios.find((r) => r.id === id) || store.formats.ratios[0];
  if (!ratio) return;
  form.fmt = ratio.id;
  if (form.quality !== "custom") form.quality = pickSize(ratio.sizes, form.quality, store.info.expert);
}

/** Nach Aenderungen an den Einstellungen: Grenzen und Workflows neu laden. */
export async function reloadLimits() {
  await refreshStatus();
  store.workflows = await api("/api/workflows");
  if (form.workflow && !store.workflows.some((w) => w.id === form.workflow && usable(w))) {
    form.workflow = "";
    form.vars = {};
  }
}

export async function refreshStatus() {
  try {
    store.info = await api("/api/status");
    store.online = true;
    form.count = Math.min(form.count, store.info.max_count);
    setRatio(form.fmt); // Groesse neu waehlen, falls sie nur im Experten-Modus erlaubt ist
    // Auftrag aus einem anderen Fenster uebernehmen
    if (store.info.busy && store.job.state !== "running") watch();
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
  const keys = new Set(store.cards.map((c) => c.key));
  for (const k of [...chosenCards]) if (!keys.has(k)) chosenCards.delete(k);
}
export async function loadResults() {
  store.results = await api("/api/results");
  store.resultsLoaded = true;
  const paths = new Set(store.results.map((r) => r.path));
  for (const p of [...chosen]) if (!paths.has(p)) chosen.delete(p);
}
/** Nach Aenderungen an Referenzdateien. Ein Ladefehler aendert nichts am Erfolg der Aktion. */
export async function reloadLibrary() {
  try {
    await Promise.all([loadCards(), loadRefs()]);
  } catch (e) {
    fail(e);
  }
}

/** Kategorien, fuer die ein Referenzordner eingerichtet ist. */
export const categories = () => store.info.categories || CATEGORIES;

/**
 * Bilder in den Papierkorb verschieben. kind: "results" (Pfade) oder "refs" (IDs).
 * Danach immer neu laden: Bei einem Fehler kann ein Teil schon verschoben sein.
 */
export async function moveToTrash(kind, list) {
  const field = kind === "results" ? "paths" : "ids";
  let n = 0;
  try {
    for (let i = 0; i < list.length; i += 500) n += (await post(`/api/${kind}/trash`, { [field]: list.slice(i, i + 500) })).trashed;
    toast(`${images(n)} in den Papierkorb verschoben.`);
  } catch (e) {
    fail(new Error(`${e.message} Ein Teil kann schon verschoben sein, die Liste wird neu geladen.`));
  }
  try {
    await (kind === "results" ? loadResults() : reloadLibrary());
  } catch (e) {
    fail(e);
  }
  return n > 0;
}

/** Bilder haben nach dem Verschieben eine neue ID: Szene und Auswahl mitziehen. */
export function renameRefs(map) {
  for (const r of form.refs) if (map.has(r.id)) r.id = map.get(r.id);
  for (const id of [...picked]) if (map.has(id)) { picked.delete(id); picked.add(map.get(id)); }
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
    ...(form.quality === "custom" ? { width: form.width, height: form.height } : { quality: form.quality }),
    engine: form.engine,
    workflow_id: form.workflow || null,
    project: form.project,
    name: form.name,
    seed: form.seed ?? null,
    count: form.count,
    vars,
    single_subject: form.single,
    realism: form.realism,
    nsfw: form.nsfw,
    raw_prompt: form.raw,
    loras: form.loras.filter((l) => l.enabled).map((l) => ({ file: l.file, strength: Number(l.strength), enabled: true })),
    commercial: form.commercial,
    prompt_assist: form.promptAssist,
    ...(form.poseSource && !form.test && store.workflows.find((w) => w.id === form.workflow)?.needs?.includes("pose_map") ? { pose_source: form.poseSource.id } : {}),
    test_workflows: form.test ? [...form.testPick] : [],
  };
}

/** Wuerde ein neuer Auftrag sofort starten? (Stand der letzten Abfrage, es entscheidet der Server.) */
export const startsNow = () => store.job.state !== "running" && !store.queue.paused && !store.queue.queued.length;

/** Genau ein Auftrag pro Klick; keine Wiederholung. Ergebnis: "running", "queued" oder null bei Fehler. */
export async function generate() {
  if (store.starting) return null;
  store.starting = true;
  try {
    if (form.test && !form.testPick.length) {
      toast("Testmodus: bitte mindestens ein Modell auswählen.", true);
      return null;
    }
    const r = await post("/api/generate", requestBody());
    if (r.skipped?.length) toast(`${r.skipped.length} Modell(e) übersprungen: ${r.skipped.map((s) => `${s.id} (${s.reason})`).join("; ")}`, true);
    if (r.merged) {
      await watch();
      toast("Zum wartenden Testauftrag hinzugefügt (nach Modell sortiert, zählt als ein Auftrag).");
      return "queued";
    }
    if (r.state === "queued") {
      await watch();
      toast(`In der Warteschlange auf Platz ${r.position}.${store.queue.paused ? " Sie ist pausiert." : ""}`);
      return "queued";
    }
    toast("Auftrag gestartet.");
    await watch();
    return "running";
  } catch (e) {
    fail(e);
    watch();
    return null;
  } finally {
    store.starting = false;
  }
}

// --- Auftraege und Warteschlange ---
let timer;
let run = 0; // nur die zuletzt begonnene Abfrage zaehlt
let seen = null; // bereits gemeldete Auftraege aus dem Verlauf
let viewOpen = false;

/** Solange die Ansicht „Warteschlange“ offen ist, wird auch ohne laufenden Auftrag abgefragt. */
export function setQueueOpen(open) {
  viewOpen = open;
  watch();
}

/** Liest Auftrag und Warteschlange; fragt nur weiter ab, solange etwas laeuft oder die Ansicht offen ist. */
export async function watch() {
  clearTimeout(timer);
  const me = ++run;
  const before = store.job;
  try {
    const { running: job, ...queue } = await api("/api/queue");
    if (me !== run) return; // inzwischen gab es eine Aktion oder neuere Abfrage
    setQueue(queue, job);
    store.job = job;
    if (store.cancelling && (job.id !== store.cancelling || job.state !== "running")) store.cancelling = "";
    if (before.state === "running" && job.state === "idle")
      toast("Der Auftrag ist nicht mehr bekannt. Wurde der Studio-Server neu gestartet, ist auch die Warteschlange leer.", true);
    announce(queue.history);
    // Der Server meldet „fertig“ kurz vor dem Eintrag im Verlauf und dem Start des naechsten Auftrags.
    const settling = job.state !== "idle" && !queue.history.some((h) => h.id === job.id);
    const active = job.state === "running" || settling || (store.queue.queued.length > 0 && !queue.paused);
    if (active) timer = setTimeout(watch, 700);
    else if (viewOpen) timer = setTimeout(watch, 3000);
  } catch {
    if (me === run && (viewOpen || before.state === "running" || store.queue.queued.length)) timer = setTimeout(watch, 4000);
  }
}

function setQueue(queue, job = store.job) {
  // Liste und laufender Auftrag werden nacheinander gelesen: Ein eben gestarteter kann in beiden stehen.
  store.queue = { ...queue, queued: queue.queued.filter((q) => job.state === "idle" || q.id !== job.id) };
}

let finishHook = () => false;
/** fn(eintrag) → true, wenn die Meldung schon uebernommen wurde (z. B. Gesichts-Korrektur). */
export function setFinishHook(fn) {
  finishHook = fn;
}

/** Beendete Auftraege genau einmal melden, auch wenn der naechste schon laeuft. */
function announce(history) {
  const fresh = seen ? history.filter((h) => !seen.has(h.id)) : [];
  seen = new Set([...(seen || []), ...history.map((h) => h.id)]);
  if (!fresh.length) return;
  for (const h of fresh) {
    if (finishHook(h)) continue;
    if (h.state === "error") toast(`„${h.summary.name || "Auftrag"}“ ist fehlgeschlagen: ${h.error || "unbekannter Fehler"}`, true);
    else toast(`„${h.summary.name || "Auftrag"}“ ${h.state === "cancelled" ? "abgebrochen" : "fertig"}.`);
  }
  refreshStatus();
  if (store.resultsLoaded) loadResults().catch(fail);
}

/** Aktion auf der Warteschlange (remove, move, clear, pause). */
export async function queueAction(action, body = {}) {
  store.queueBusy = true;
  run++; // laufende Abfrage verwerfen, sie kennt die Aenderung noch nicht
  let ok = false;
  try {
    const { paused, max, queued, history } = await post("/api/queue/" + action, body);
    setQueue({ paused, max, queued, history });
    ok = true;
  } catch (e) {
    fail(e);
  }
  await watch();
  store.queueBusy = false;
  return ok;
}

export async function cancelJob() {
  const { id, summary } = store.job;
  const more = store.queue.queued.length > 0 && !store.queue.paused;
  const ok = await ask({
    title: `„${summary?.name || "Auftrag"}“ abbrechen?`,
    text: "Fertige Bilder bleiben erhalten, die restlichen dieses Auftrags entfallen." +
      (more ? " Danach startet der nächste Auftrag aus der Warteschlange." : ""),
    confirm: "Auftrag abbrechen",
    cancel: "Weiterlaufen lassen",
    danger: true,
  });
  if (!ok) return;
  try {
    // Waehrend der Rueckfrage kann schon der naechste Auftrag gestartet sein: den nicht treffen.
    const now = await api("/api/job");
    if (now.id !== id || now.state !== "running") {
      toast("Dieser Auftrag war schon beendet. Es wurde nichts abgebrochen.");
    } else {
      store.cancelling = id;
      await post("/api/job/cancel", { id });
    }
  } catch (e) {
    store.cancelling = "";
    fail(e);
  }
  watch();
}
