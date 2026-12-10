// Meldungen, Rueckfragen, Darstellung und ungespeicherte Eingaben.
// dialogs: Stapel der offenen Fenster; Meldungen erscheinen nur im obersten (sonst doppelt).
export const ui = $state({ toasts: [], dialogs: [], ask: null, help: false, theme: readTheme() });
export const unsaved = $state({ card: false, info: false, note: false, faces: false, config: false });

let nextId = 1;
/** action: { label, run } zeigt einen Knopf in der Meldung. */
export function toast(text, bad = false, action = null) {
  const id = nextId++;
  ui.toasts = [...ui.toasts.slice(-2), { id, text, bad, action }];
  setTimeout(() => closeToast(id), action ? 20000 : bad ? 9000 : 4500);
}
export function closeToast(id) {
  ui.toasts = ui.toasts.filter((t) => t.id !== id);
}
export const fail = (e) => toast(e.message, true);

/**
 * Rueckfrage. Ergebnis: null bei Abbruch, sonst true bzw. der eingegebene Text.
 * opts: { title, text, confirm, cancel, danger, input: { label, value, hint } }
 */
export function ask(opts) {
  ui.ask?.resolve(null);
  return new Promise((resolve) => {
    ui.ask = {
      ...opts,
      resolve: (v) => {
        ui.ask = null;
        resolve(v);
      },
    };
  });
}

/** true, wenn die Ansicht verlassen werden darf. */
export async function mayLeave(keys = Object.keys(unsaved)) {
  if (!keys.some((k) => unsaved[k])) return true;
  const ok = await ask({
    title: "Änderungen verwerfen?",
    text: "Deine Eingaben sind noch nicht gespeichert.",
    confirm: "Verwerfen",
    danger: true,
  });
  if (!ok) return false;
  keys.forEach((k) => (unsaved[k] = false));
  return true;
}

const lightQuery = matchMedia("(prefers-color-scheme: light)");
function readTheme() {
  try {
    const t = localStorage.getItem("studio-theme");
    return ["dark", "light", "system"].includes(t) ? t : "dark";
  } catch {
    return "dark";
  }
}
function applyTheme() {
  const t = ui.theme === "system" ? (lightQuery.matches ? "light" : "dark") : ui.theme;
  document.documentElement.dataset.theme = t;
}
export function setTheme(t) {
  ui.theme = t;
  try {
    localStorage.setItem("studio-theme", t);
  } catch {}
  applyTheme();
}
lightQuery.addEventListener("change", applyTheme);
applyTheme();

addEventListener("beforeunload", (e) => {
  if (Object.values(unsaved).some(Boolean)) e.preventDefault();
});
