// Uebersetzen und Prompt verbessern. Liegt ausserhalb der Seite, damit ein Vorschlag den Seitenwechsel uebersteht.
import { api, explain, post } from "./api.js";
import { form } from "./store.svelte.js";
import { ask } from "./ui.svelte.js";

export const helper = $state({
  busy: "", // "" | "translate" | "assist"
  error: "",
  setup: false, // Uebersetzer fehlt
  result: null, // { kind, original, ... }
  draft: "",
  undo: null, // { before, after }
});

let controller;

async function request(kind, url, body) {
  controller?.abort();
  const mine = (controller = new AbortController());
  Object.assign(helper, { busy: kind, error: "", setup: false, result: null });
  try {
    const r = await post(url, body, mine.signal);
    return mine === controller ? r : null;
  } catch (e) {
    if (mine !== controller) return null;
    helper.error = explain(e);
    if (kind === "translate" && e.status === 400) await offerSetup(mine);
    return null;
  } finally {
    if (mine === controller) helper.busy = "";
  }
}

/** Nur anbieten, wenn wirklich der Uebersetzer fehlt und nicht Ollama zustaendig ist. */
async function offerSetup(mine) {
  try {
    const [status, llm] = await Promise.all([api("/api/translate/status"), api("/api/llm/status")]);
    if (mine === controller) helper.setup = !status.ready && !(llm.provider === "ollama" && llm.model);
  } catch {}
}

export async function translate() {
  const original = form.scene;
  const r = await request("translate", "/api/translate", { text: original });
  if (r) Object.assign(helper, { result: { kind: "translate", original, changes: [], notes: [], ...r }, draft: r.text });
}

export async function improve() {
  const original = form.scene;
  const r = await request("assist", "/api/assist", {
    scene: original,
    engine: form.engine,
    refs: form.refs.map((x) => ({ role: x.role, name: x.label })),
    realism: form.realism,
  });
  if (r) Object.assign(helper, { result: { ...r, kind: "assist", original }, draft: r.improved });
}

export function stopWaiting() {
  controller?.abort();
  controller = null;
  helper.busy = "";
}

export function discard() {
  helper.result = null;
}

export function accept() {
  const r = helper.result;
  form.promptAssist = r ? { text: helper.draft, kind: r.kind, original: r.original, provider: r.provider || "rules", translator: r.translator ?? (r.kind === "translate" ? r.provider : null), llm_model: r.llm_model ?? null, version: r.version ?? null } : null;
  helper.undo = { before: form.scene, after: helper.draft };
  form.scene = helper.draft;
  helper.result = null;
}

export async function undo() {
  const { before, after } = helper.undo;
  if (form.scene !== after && !(await ask({
    title: "Früheren Text wiederherstellen?",
    text: "Was du nach dem Übernehmen geändert hast, geht dabei verloren.",
    confirm: "Wiederherstellen", danger: true,
  }))) return;
  form.scene = before;
  helper.undo = null;
}
