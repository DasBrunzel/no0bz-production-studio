// Rueckfragen und Ablauf fuer den Papierkorb (Galerie, Referenzen, Detailansichten).
import { images } from "./labels.js";
import { form, moveToTrash, store } from "./store.svelte.js";
import { ask } from "./ui.svelte.js";

const HINT = "Samt Begleitdateien wird alles in _papierkorb verschoben, nicht endgültig gelöscht.";
const hiddenText = (n) => (n ? `${n} davon ${n === 1 ? "ist" : "sind"} gerade durch Filter ausgeblendet. ` : "");
export const jobsOpen = () => store.job.state === "running" || store.queue.queued.length > 0;

/** true, wenn mindestens ein Bild verschoben wurde. list: Ergebnisse mit path und status */
export async function trashResults(list, hidden = 0) {
  const ok = list.filter((r) => r.status === "approved").length;
  const approved = !ok ? "" : list.length === 1 ? "Das Bild ist freigegeben. " : `Darunter ${ok === 1 ? "ist 1 freigegebenes Bild" : `sind ${ok} freigegebene Bilder`}. `;
  const yes = await ask({
    title: `${images(list.length)} in den Papierkorb?`,
    text: approved + hiddenText(hidden) + HINT,
    confirm: "In den Papierkorb", danger: true,
  });
  return yes ? moveToTrash("results", list.map((r) => r.path)) : false;
}

export async function trashRefs(ids, hidden = 0) {
  const scene = form.refs.filter((r) => ids.includes(r.id)).length;
  const yes = await ask({
    title: `${images(ids.length)} in den Papierkorb?`,
    text: hiddenText(hidden) +
      (scene ? (ids.length === 1 ? "Das Bild gehört zur aktuellen Szene. " : `${images(scene)} davon ${scene === 1 ? "gehört" : "gehören"} zur aktuellen Szene. `) : "") +
      (jobsOpen() ? "Laufende oder wartende Aufträge mit diesen Bildern können danach fehlschlagen. " : "") + HINT,
    confirm: "In den Papierkorb", danger: true,
  });
  return yes ? moveToTrash("refs", ids) : false;
}
