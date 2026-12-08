// Modelle kopieren: laeuft im Server weiter, deshalb ausserhalb der Seite gehalten.
import { api, post } from "./api.js";
import { toast } from "./ui.svelte.js";

export const cp = $state({
  job: { state: "idle" },
  cancelling: false,
  finished: 0, // zaehlt beendete Vorgaenge: Anlass, den Katalog neu zu laden
});

let timer;
let run = 0; // nur die zuletzt begonnene Abfrage zaehlt

/** Stand lesen; fragt nur weiter ab, solange ein Kopiervorgang laeuft. */
export async function watchCopy() {
  clearTimeout(timer);
  const me = ++run;
  const before = cp.job;
  try {
    const job = await api("/api/models/copy");
    if (me !== run) return;
    cp.job = job;
    if (job.state === "running") timer = setTimeout(watchCopy, 1000);
    else {
      cp.cancelling = false;
      if (before.state === "running") report(job);
    }
  } catch (e) {
    if (me !== run) return;
    if (before.state === "running") timer = setTimeout(watchCopy, 4000);
    else if (e.status !== 404) throw e;
  }
}

function report(job) {
  cp.finished++;
  const n = job.copied?.length || 0;
  if (job.state === "done") toast(`${n} ${n === 1 ? "Modell" : "Modelle"} kopiert${job.verify ? " und geprüft" : ""}.`);
  else if (job.state === "cancelled") toast(`Kopieren abgebrochen. ${n} fertige ${n === 1 ? "Datei bleibt" : "Dateien bleiben"} erhalten, die angefangene wurde gelöscht.`);
  else toast(job.error || "Kopieren fehlgeschlagen.", true);
}

export async function startCopy(source, items, verify) {
  run++; // laufende Abfrage verwerfen, sie kennt den neuen Vorgang noch nicht
  const job = await post("/api/models/copy", { source, items, verify, confirm: true });
  cp.cancelling = false;
  cp.job = job;
  watchCopy();
}

export async function cancelCopy() {
  cp.cancelling = true;
  try {
    await post("/api/models/copy/cancel", {});
  } catch (e) {
    cp.cancelling = false;
    toast(e.message, true);
  }
  watchCopy().catch(() => {});
}
