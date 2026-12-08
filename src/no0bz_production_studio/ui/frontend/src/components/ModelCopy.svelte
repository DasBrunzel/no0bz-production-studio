<script>
  // Modelle aus einer anderen ComfyUI-Installation kopieren: echte Kopie, Quelle wird nur gelesen, nichts wird ueberschrieben.
  import { api, explain, post } from "../lib/api.js";
  import { cancelCopy, cp, startCopy, watchCopy } from "../lib/copy.svelte.js";
  import { dl } from "../lib/downloads.svelte.js";
  import { bytesLabel, duration, num } from "../lib/labels.js";
  import { fail } from "../lib/ui.svelte.js";
  import Icon from "./Icon.svelte";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let source = $state("");
  let scan = $state.raw(null);
  let picked = $state({}); // "ordner/rel" -> true
  let busy = $state(false);
  let error = $state("");
  let verify = $state(true);
  let confirming = $state(false);

  watchCopy().catch(fail); // laufenden Vorgang uebernehmen

  const key = (i) => `${i.folder}/${i.rel}`;
  const groups = $derived(scan ? Object.entries(Object.groupBy(scan.items, (i) => i.folder)) : []);
  const chosen = $derived(scan ? scan.items.filter((i) => i.status === "new" && picked[key(i)]) : []);
  const chosenBytes = $derived(chosen.reduce((a, i) => a + i.size, 0));
  const tooBig = $derived(scan && chosenBytes * 1.02 > scan.free_bytes);

  const job = $derived(cp.job);
  const running = $derived(job.state === "running");
  const part = $derived(job.total > 0 ? Math.min(1, job.done / job.total) : null);
  const rest = $derived(running && job.speed_mb_s > 0 && job.total > job.done ? (job.total - job.done) / 2 ** 20 / job.speed_mb_s : null);
  const gb = (b) => bytesLabel(b);

  async function find(e) {
    e?.preventDefault();
    busy = true;
    error = "";
    confirming = false;
    try {
      scan = await post("/api/models/copy/scan", { source: source.trim() });
      picked = Object.fromEntries(scan.items.filter((i) => i.status === "new").map((i) => [key(i), true]));
    } catch (err) {
      scan = null;
      error = explain(err);
    }
    busy = false;
  }
  // Nach einem beendeten Vorgang die Liste neu einlesen: Kopierte stehen dann als vorhanden da.
  let seen = cp.finished;
  $effect(() => {
    if (cp.finished !== seen) {
      seen = cp.finished;
      if (scan) find();
    }
  });

  function toggleFolder(items, on) {
    const next = { ...picked };
    for (const i of items) if (i.status === "new") next[key(i)] = on;
    picked = next;
  }
  async function go() {
    busy = true;
    try {
      await startCopy(source.trim(), chosen.map((i) => ({ folder: i.folder, rel: i.rel })), verify);
      confirming = false;
    } catch (err) {
      fail(err);
    }
    busy = false;
  }
  const label = { new: "neu", exists: "schon vorhanden", differs: "vorhanden, andere Größe (bleibt unverändert)" };
</script>

<div class="stack copy">
  <h3>Aus anderer ComfyUI-Installation kopieren</h3>
  <p class="muted small">
    Gib den Ordner einer anderen ComfyUI-Installation an (oder deren <span class="mono">models</span>-Ordner). Die Dateien werden echt kopiert, nicht verknüpft.
    Die Quelle wird nur gelesen. Vorhandene Dateien werden nie überschrieben. Danach wird jede Kopie mit dem Original verglichen.
  </p>

  <form class="row end" onsubmit={find}>
    <label class="field grow"><span>Quelle</span>
      <input class="input mono" spellcheck="false" autocapitalize="off" placeholder="z. B. D:\ComfyUI oder /mnt/daten/ComfyUI" bind:value={source} disabled={running} />
    </label>
    <button class="btn" disabled={busy || running || !source.trim()}><Icon name="scan" size={16} />{busy && !scan ? "Sucht …" : "Modelle suchen"}</button>
  </form>
  {#if error}<Note tone="warn">{error}</Note>{/if}

  {#if job.state !== "idle"}
    <div class="job stack">
      <div class="head">
        <div>
          <b class="mono">{job.file}</b>
          <p class="muted small" role="status">
            {#if running}{cp.cancelling ? "Wird abgebrochen …" : job.phase === "verify" ? "Kopie wird geprüft" : "Wird kopiert"}, Datei {job.index} von {job.files}
            {:else if job.state === "done"}Fertig{job.elapsed != null ? ` nach ${duration(job.elapsed)}` : ""}: {job.copied.length} kopiert{job.verify ? " und geprüft" : ""}
            {:else if job.state === "cancelled"}Abgebrochen: {job.copied.length} fertige Dateien bleiben, die angefangene wurde gelöscht
            {:else}Mit Fehlern beendet: {job.copied.length} kopiert, {job.failed.length} fehlgeschlagen{/if}
          </p>
        </div>
        {#if running}<button type="button" class="btn" disabled={cp.cancelling} onclick={cancelCopy}><Icon name="stop" size={16} />Abbrechen</button>{/if}
      </div>
      {#if running}
        <progress aria-label="Fortschritt des Kopierens" max="1" value={part ?? undefined}></progress>
        <p class="numbers">
          <span>{gb(job.done)} von {gb(job.total)}{part != null ? ` (${Math.floor(part * 100)} %)` : ""}</span>
          <span>{job.speed_mb_s > 0 ? `${num(job.speed_mb_s)} MB/s` : "Geschwindigkeit wird gemessen"}</span>
          {#if rest != null}<span>noch etwa {duration(rest)}</span>{/if}
        </p>
        <p class="muted small">Das Kopieren läuft weiter, auch wenn du die Seite verlässt. Das Studio darf dabei nicht beendet oder neu gestartet werden.</p>
      {/if}
      {#each job.failed || [] as f (f.folder + f.file)}<Note tone="bad"><span class="mono">{f.folder}/{f.file}</span>: {f.error}</Note>{/each}
      {#if job.state === "error" && job.error && !job.failed?.length}<Note tone="bad">{job.error}</Note>{/if}
    </div>
  {/if}

  {#if scan}
    <p>
      <b>{scan.new_count} {scan.new_count === 1 ? "neues Modell" : "neue Modelle"}</b> ({gb(scan.new_bytes)}) von {scan.items.length} gefundenen.
      <span class="muted small">Ziel: <span class="mono">{scan.target}</span>, frei: {gb(scan.free_bytes)}</span>
    </p>
    {#each groups as [folder, items] (folder)}
      {@const fresh = items.filter((i) => i.status === "new")}
      <details open={fresh.length > 0}>
        <summary>
          <b class="mono">{folder}</b> <span class="muted small">({items.length}, davon {fresh.length} neu)</span>
        </summary>
        {#if fresh.length}
          <div class="row small">
            <button type="button" class="btn quiet" disabled={running} onclick={() => toggleFolder(items, true)}>Alle neuen wählen</button>
            <button type="button" class="btn quiet" disabled={running} onclick={() => toggleFolder(items, false)}>Keine</button>
          </div>
        {/if}
        <ul>
          {#each items as i (key(i))}
            <li>
              <label class="check">
                <input type="checkbox" disabled={i.status !== "new" || running} checked={i.status === "new" && !!picked[key(i)]}
                  onchange={(e) => (picked = { ...picked, [key(i)]: e.currentTarget.checked })} />
                <span class="mono">{i.rel}</span>
              </label>
              <span class="muted small">{bytesLabel(i.size)}</span>
              {#if i.status === "new"}<Mark icon="plus" tone="ok" label={label.new} />
              {:else}<Mark icon={i.status === "exists" ? "check" : "alert"} tone={i.status === "exists" ? "ok" : "warn"} label={label[i.status]} />{/if}
            </li>
          {/each}
        </ul>
      </details>
    {:else}
      <Note>In dieser Installation wurden keine Modelldateien gefunden.</Note>
    {/each}

    {#if scan.new_count}
      <label class="check"><input type="checkbox" bind:checked={verify} disabled={running} />Kopien mit Prüfsumme gegen das Original prüfen (empfohlen, dauert etwas länger)</label>
      {#if tooBig}<Note tone="bad">Zu wenig Speicherplatz für die Auswahl: {gb(chosenBytes)} nötig, {gb(scan.free_bytes)} frei.</Note>{/if}
      {#if dl.job.state === "running"}<Note tone="warn">Ein Download läuft gerade. Beides gleichzeitig belastet die Platte, funktioniert aber.</Note>{/if}
      {#if !confirming}
        <div><button type="button" class="btn primary" disabled={running || busy || !chosen.length || tooBig} onclick={() => (confirming = true)}>
          <Icon name="download" size={16} />{chosen.length} {chosen.length === 1 ? "Datei" : "Dateien"} kopieren … ({bytesLabel(chosenBytes)})</button></div>
      {:else}
        <Note tone="warn">{chosen.length} {chosen.length === 1 ? "Datei" : "Dateien"} ({bytesLabel(chosenBytes)}) werden in <span class="mono">{scan.target}</span> kopiert. Das Original bleibt unverändert, vorhandene Dateien werden nicht überschrieben.</Note>
        <div class="row">
          <button type="button" class="btn primary" disabled={busy} onclick={go}>{busy ? "Wird gestartet …" : "Ja, jetzt kopieren"}</button>
          <button type="button" class="btn quiet" disabled={busy} onclick={() => (confirming = false)}>Abbrechen</button>
        </div>
      {/if}
    {/if}
  {/if}
</div>

<style>
  .copy { gap: 14px; }
  .grow { flex: 1; min-width: 240px; }
  .head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px 16px; }
  .head > div { min-width: 0; overflow-wrap: anywhere; }
  .job { gap: 10px; padding: 16px 18px; border: 1px solid var(--line); border-radius: 10px; background: var(--surface); }
  progress { width: 100%; height: 8px; accent-color: var(--accent); }
  .numbers { display: flex; flex-wrap: wrap; gap: 4px 20px; font-variant-numeric: tabular-nums; }
  details { border-top: 1px solid var(--line); padding: 10px 0; }
  summary { cursor: pointer; padding: 2px 0; }
  ul { margin: 6px 0 0; padding: 0; list-style: none; }
  li { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 6px 0; }
  li .check { min-width: 0; overflow-wrap: anywhere; flex: 1; }
</style>
