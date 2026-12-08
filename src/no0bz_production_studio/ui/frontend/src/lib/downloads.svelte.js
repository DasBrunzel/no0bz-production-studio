// Modell-Download: laeuft im Server weiter, deshalb ausserhalb der Seite gehalten.
import { api, post } from "./api.js";
import { toast } from "./ui.svelte.js";

export const dl = $state({
  job: { state: "idle" },
  cancelling: false,
  finished: 0, // zaehlt beendete Downloads: Anlass, den Katalog neu zu laden
});

let timer;
let run = 0; // nur die zuletzt begonnene Abfrage zaehlt

/** Stand lesen; fragt nur weiter ab, solange ein Download laeuft. */
export async function watchDownload() {
  clearTimeout(timer);
  const me = ++run;
  const before = dl.job;
  try {
    const job = await api("/api/models/download");
    if (me !== run) return;
    dl.job = job;
    if (job.state === "running") timer = setTimeout(watchDownload, 1000);
    else {
      dl.cancelling = false;
      if (before.state === "running") report(before, job);
    }
  } catch (e) {
    if (me !== run) return;
    if (before.state === "running") timer = setTimeout(watchDownload, 4000);
    else if (e.status !== 404) throw e;
  }
}

function report(before, job) {
  dl.finished++;
  if (job.state === "done") toast(`${job.file} ist geladen. ${job.sha256_ok ? "Die Prüfsumme stimmt." : "Für diese Datei gibt es keine Prüfsumme."}`);
  else if (job.state === "cancelled") toast("Download abgebrochen. Die angefangene Datei wurde gelöscht.");
  else if (job.state === "error") toast(`${job.file}: ${job.error || "Download fehlgeschlagen."}`, true);
  else toast(`Der Download von ${before.file} ist nicht mehr bekannt. Wurde der Studio-Server neu gestartet, musst du ihn neu beginnen.`, true);
}

/** Katalogeintrag (file) oder eigene Hugging-Face-Adresse ({ url, folder }). */
export async function startDownload(what) {
  run++; // laufende Abfrage verwerfen, sie kennt den neuen Download noch nicht
  const job = await post("/api/models/download", { ...(typeof what === "string" ? { file: what } : what), confirm: true });
  dl.cancelling = false;
  dl.job = job;
  watchDownload();
}

export async function cancelDownload() {
  dl.cancelling = true;
  try {
    await post("/api/models/download/cancel", {});
  } catch (e) {
    dl.cancelling = false;
    toast(e.message, true);
  }
  watchDownload().catch(() => {});
}
