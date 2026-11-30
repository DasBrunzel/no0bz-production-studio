// Gesichts-Korrektur: Auftraege verfolgen und beim Ende auf das neue Bild hinweisen.
import { api, post, qs } from "./api.js";
import { openOverlay, route, swapOverlay } from "./router.svelte.js";
import { loadResults, setFinishHook, store, watch } from "./store.svelte.js";
import { fail, toast } from "./ui.svelte.js";

export const isFix = (workflow) => !!workflow?.startsWith("face_fix.");

/** In diesem Fenster gestartete Korrekturen: { id, source, index, title, ref, ended, path, problem, hint, error } */
export const fixes = $state({ list: [] });

/** Pfad → "pending" | "ok" | "wrong" | "unknown": Gehoert der Wert danach zum korrigierten Gesicht? */
export const places = $state({});
const checks = new Map();

const center = (b) => (b[0] + b[2]) / 2;
function overlap(a, b) {
  const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]);
  const h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
  if (w <= 0 || h <= 0) return 0;
  const area = (r) => (r[2] - r[0]) * (r[3] - r[1]);
  return (w * h) / (area(a) + area(b) - w * h);
}

/**
 * Das Backend misst nachher das Gesicht, das waagerecht am naechsten liegt. Verschwindet das korrigierte,
 * ist das eine andere Person. Deshalb pruefen, ob dieses Gesicht wirklich an der alten Stelle liegt.
 */
export function checkPlace(path, fix) {
  if (!fix.after) return Promise.resolve("ok"); // dafuer gibt es eine eigene Warnung
  if (!checks.has(path)) {
    places[path] = "pending";
    const detect = (p) => api("/api/faces/detect?" + qs({ path: p }));
    checks.set(path, Promise.all([detect(fix.source), detect(path)]).then(([before, now]) => {
      const old = before.faces.find((f) => f.index === fix.face_index)?.bbox;
      if (!old) return "unknown";
      const measured = [...now.faces].sort((a, b) => Math.abs(center(a.bbox) - center(old)) - Math.abs(center(b.bbox) - center(old)))[0];
      return measured && overlap(measured.bbox, old) >= 0.15 ? "ok" : "wrong";
    }).catch(() => "unknown").then((result) => {
      if (result === "unknown") checks.delete(path); // beim naechsten Oeffnen erneut versuchen
      return (places[path] = result);
    }));
  }
  return checks.get(path);
}

/** null oder { tone, text }. Das Backend warnt nicht, wenn nachher gar kein Gesicht erkannt wird. */
export function fixProblem(fix, warnings = [], place = "ok") {
  if (place === "wrong") return { tone: "bad", text: "An der korrigierten Stelle wurde kein Gesicht erkannt. Der gemessene Wert gehört zu einer anderen Person und wird nicht angezeigt. Prüfe das Bild genau." };
  if (!fix.after) return { tone: "bad", text: "Nach der Korrektur wurde kein Gesicht erkannt. Prüfe das Bild genau oder versuche einen anderen Seed oder eine andere Referenz." };
  if (warnings.length) return { tone: "bad", text: "Ähnlichkeit gesunken. Prüfe das Bild oder versuche einen anderen Seed oder eine andere Referenz." };
  return null;
}

export async function startFix(body, title) {
  const r = await post("/api/faces/fix", body);
  fixes.list = [...fixes.list, { id: r.job, source: body.path, index: body.index, title, ref: body.ref_file, ended: "", path: "", problem: null, hint: "", error: "" }].slice(-20);
  toast(r.state === "queued" ? `Korrektur in der Warteschlange auf Platz ${r.position}.` : "Korrektur gestartet.");
  await watch();
}

/** Ergebnis oeffnen, egal ob gerade eine andere Ansicht offen ist. */
export function openResult(path) {
  const overlay = ["ergebnis", "karte", "ansicht", "vergleich"].some((k) => route.params[k]);
  if (overlay) return swapOverlay({ ergebnis: path });
  openOverlay({ ergebnis: path });
}

/** Der Verlauf nennt vollstaendige Pfade, die Galerie relative. */
async function findResult(h) {
  await loadResults();
  const full = (h.result_paths?.[0] || "").replaceAll("\\", "/");
  return full && store.results.find((r) => full.endsWith("/" + r.path));
}

function update(id, values) {
  fixes.list = fixes.list.map((f) => (f.id === id ? { ...f, ...values } : f));
}

async function finished(h) {
  if (h.state !== "done") {
    update(h.id, { ended: h.state, error: h.error || "" });
    toast(h.state === "cancelled" ? "Korrektur abgebrochen." : `Korrektur fehlgeschlagen: ${h.error || "unbekannter Fehler"}`, h.state !== "cancelled");
    return;
  }
  try {
    const item = await findResult(h);
    if (!item) throw new Error("Die Korrektur ist fertig, das neue Bild wurde aber nicht gefunden. Sieh in der Galerie nach.");
    const full = await api("/api/result?" + qs({ path: item.path }));
    const fix = full.meta?.face_fix;
    const problem = fix ? fixProblem(fix, full.warnings, await checkPlace(item.path, fix)) : null;
    // Ohne erkennbares Gesicht im gewaehlten Bild nimmt das Backend ein anderes.
    const wanted = fixes.list.find((f) => f.id === h.id)?.ref;
    const used = full.meta?.face_fix?.ref_file;
    const hint = wanted && used && wanted !== used ? `Im gewählten Referenzbild ${wanted} war kein Gesicht erkennbar. Verwendet wurde ${used}.` : "";
    update(h.id, { ended: "done", path: item.path, problem, hint });
    toast(["Korrektur fertig.", problem?.text, hint].filter(Boolean).join(" "), !!(problem || hint), { label: "Ergebnis öffnen", run: () => openResult(item.path) });
  } catch (e) {
    update(h.id, { ended: "done" });
    fail(e);
  }
}

setFinishHook((h) => {
  if (!isFix(h.summary?.workflow)) return false;
  finished(h);
  return true;
});

/** Aktueller Stand einer verfolgten Korrektur. */
export function fixState(f) {
  if (f.ended) return f.ended;
  const pos = store.queue.queued.findIndex((q) => q.id === f.id);
  if (pos >= 0) return "queued";
  if (store.job.id === f.id) return store.job.state;
  const old = store.queue.history.find((h) => h.id === f.id);
  return old ? old.state : "unknown";
}
