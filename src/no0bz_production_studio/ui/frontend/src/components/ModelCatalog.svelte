<script>
  import { api, explain } from "../lib/api.js";
  import { cancelDownload, dl, watchDownload } from "../lib/downloads.svelte.js";
  import { duration, fileSize, host, num } from "../lib/labels.js";
  import { fail } from "../lib/ui.svelte.js";
  import DownloadDialog from "./DownloadDialog.svelte";
  import Icon from "./Icon.svelte";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let data = $state.raw(null);
  let error = $state("");
  let notice = $state("");
  let loading = $state(false);
  let onlyMissing = $state(false);
  let asking = $state.raw(null); // Modell, fuer das die Rueckfrage offen ist

  async function load() {
    loading = true;
    try {
      data = await api("/api/models/catalog");
      error = "";
    } catch (e) {
      error = explain(e);
    }
    loading = false;
  }
  // Beim Oeffnen und nach jedem beendeten Download
  $effect(() => {
    dl.finished;
    load();
  });
  watchDownload().catch(fail); // laufenden Download uebernehmen

  const models = $derived(data?.models || []);
  const installed = $derived(models.filter((m) => m.installed).length);
  const manualMissing = $derived(models.filter((m) => m.manual && !m.installed).length);
  const unknownSize = $derived(models.filter((m) => !m.manual && !m.installed && m.size_mb == null).length);
  const list = $derived(onlyMissing ? models.filter((m) => !m.installed) : models);

  const job = $derived(dl.job);
  const running = $derived(job.state === "running");
  const part = $derived(job.total > 0 ? Math.min(1, job.done / job.total) : null);
  const rest = $derived(running && job.speed_mb_s > 0 && job.total > job.done ? (job.total - job.done) / 2 ** 20 / job.speed_mb_s : null);
  const mb = (bytes) => num((bytes || 0) / 2 ** 20, 0);

  function status(m) {
    if (!m.installed) return { icon: "minus", tone: "warn", label: "fehlt" };
    if (m.size_matches === false) return { icon: "alert", tone: "warn", label: "installiert, Größe weicht ab" };
    return { icon: "check", tone: "ok", label: "installiert" };
  }
  function targetDir(m) {
    const sep = data.comfy_dir.includes("\\") ? "\\" : "/";
    return [data.comfy_dir.replace(/[\\/]+$/, ""), "models", ...m.folder.split("/")].join(sep);
  }
  function changed(now) {
    asking = null;
    data = now;
    notice = "Der Katalog hat sich inzwischen geändert, zum Beispiel ist die Datei schon da. Es wurde nichts heruntergeladen. Bitte prüfe die neuen Angaben.";
  }
  function ask(m) {
    notice = "";
    asking = m;
  }
</script>

<div class="stack catalog">
  <div class="head">
    <h3>Download-Katalog</h3>
    <button type="button" class="btn quiet" disabled={loading} onclick={load}><Icon name="reload" size={16} />{loading ? "Lädt …" : "Neu laden"}</button>
  </div>

  {#if job.state !== "idle"}
    <div class="job stack">
      <div class="head">
        <div>
          <b class="mono">{job.file}</b>
          <p class="muted small" role="status">
            {#if running}{dl.cancelling ? "Wird abgebrochen …" : part === 1 ? "Wird geprüft …" : "Wird heruntergeladen"}
            {:else if job.state === "done"}Fertig{job.elapsed != null ? ` nach ${duration(job.elapsed)}` : ""}
            {:else if job.state === "cancelled"}Abgebrochen, die angefangene Datei wurde gelöscht
            {:else}Fehlgeschlagen{/if}
          </p>
        </div>
        {#if running}
          <button type="button" class="btn" disabled={dl.cancelling} onclick={cancelDownload}><Icon name="stop" size={16} />Abbrechen</button>
        {:else if job.state === "done"}
          {#if job.sha256_ok}<Mark icon="check" tone="ok" label="Prüfsumme stimmt" />{:else}<Mark icon="alert" tone="warn" label="ohne Prüfsumme" />{/if}
        {/if}
      </div>
      {#if running}
        <progress aria-label="Fortschritt des Downloads" max="1" value={part ?? undefined}></progress>
        <p class="numbers">
          <span>{mb(job.done)}{job.total ? ` von ${mb(job.total)}` : ""} MB{part != null ? ` (${Math.floor(part * 100)} %)` : ""}</span>
          <span>{job.speed_mb_s > 0 ? `${num(job.speed_mb_s)} MB/s` : "Geschwindigkeit wird gemessen"}</span>
          {#if rest != null}<span>noch etwa {duration(rest)}</span>{/if}
        </p>
        <p class="muted small">Der Download läuft weiter, auch wenn du die Seite verlässt. Das Studio darf dabei nicht beendet oder neu gestartet werden.</p>
      {/if}
      {#if job.state === "error"}<Note tone="bad">{job.error || "Unbekannter Fehler."}</Note>{/if}
    </div>
  {/if}

  {#if notice}<Note tone="warn">{notice}</Note>{/if}
  {#if error}<Note tone="warn">{error}</Note>{/if}

  {#if data}
    <div class="head">
      <p>
        <b>{installed} von {models.length} installiert</b>{#if installed < models.length}, fehlend ca. {num(data.missing_gb)} GB{/if}
        {#if manualMissing || unknownSize}
          <span class="muted small">(ohne {[manualMissing && `${manualMissing} von Hand zu ladende`, unknownSize && `${unknownSize} mit unbekannter Größe`].filter(Boolean).join(" und ")})</span>
        {/if}
      </p>
      <label class="check"><input type="checkbox" bind:checked={onlyMissing} />Nur fehlende</label>
    </div>
    {#if !data.comfy_dir}
      <Note tone="warn">Es ist kein ComfyUI-Ordner eingetragen. Deshalb ist unklar, welche Modelle schon da sind, und Downloads sind gesperrt. <a href="#/einstellungen?abschnitt=pfade">Ordner eintragen</a></Note>
    {/if}

    <ul>
      {#each list as m (m.file)}
        {@const own = running && job.file === m.file}
        <li>
          <div class="info">
            <b class="mono">{m.file}</b>
            <p class="muted small">
              Ordner <span class="mono">{m.folder}</span>, {fileSize(m.size_mb)}, Lizenz: {m.license || "nicht angegeben"}
              {#if host(m.page)}<a href={m.page} target="_blank" rel="noopener noreferrer">{host(m.page)}<Icon name="external" size={12} /></a>{/if}
            </p>
            {#if m.workflows?.length}
              <details class="small">
                <summary>{m.workflows.length === 1 ? "1 Workflow" : `${m.workflows.length} Workflows`}</summary>
                <p class="mono">{m.workflows.join(", ")}</p>
              </details>
            {/if}
            {#if m.installed_path}<p class="muted small mono path">{m.installed_path}</p>{/if}
            {#if m.note}<Note tone={m.size_matches === false ? "warn" : ""}>{m.note}</Note>{/if}
          </div>
          <div class="side">
            {#if own}<Mark icon="pending" tone="warn" label="wird geladen" />{:else}<Mark {...status(m)} />{/if}
            {#if !m.installed && !m.manual}
              <button type="button" class="btn" disabled={running || loading || !data.comfy_dir} onclick={() => ask(m)}><Icon name="download" size={16} />Herunterladen …</button>
            {:else if !m.installed}
              <span class="muted small">nur von Hand</span>
            {/if}
          </div>
        </li>
      {:else}
        <li><Mark icon="check" tone="ok" label="Es fehlt kein Modell." /></li>
      {/each}
    </ul>
  {:else if loading}
    <p class="muted">Wird geladen …</p>
  {/if}
</div>

{#if asking}
  <DownloadDialog model={asking} comfyDir={data.comfy_dir} target={targetDir(asking)} onchanged={changed} onclose={() => (asking = null)} />
{/if}

<style>
  .catalog { gap: 16px; }
  .head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px 16px; }
  .head > div { min-width: 0; overflow-wrap: anywhere; }
  .job { gap: 10px; padding: 16px 18px; border: 1px solid var(--line); border-radius: 10px; background: var(--surface); }
  progress { width: 100%; height: 8px; accent-color: var(--accent); }
  .numbers { display: flex; flex-wrap: wrap; gap: 4px 20px; font-variant-numeric: tabular-nums; }
  ul { margin: 0; padding: 0; list-style: none; }
  li { display: flex; justify-content: space-between; align-items: flex-start; gap: 24px; padding: 14px 0; border-top: 1px solid var(--line); }
  .info { display: flex; flex-direction: column; gap: 4px; min-width: 0; overflow-wrap: anywhere; }
  .info a { display: inline-flex; align-items: center; gap: 4px; margin-left: 6px; }
  .info summary { display: inline-block; padding: 2px 0; font-weight: 450; }
  .info details[open] > summary { margin-bottom: 2px; }
  .path { font-size: 11.5px; }
  .side { display: flex; flex-direction: column; align-items: flex-end; gap: 10px; flex: none; }
  @media (max-width: 760px) {
    li { flex-direction: column; gap: 10px; }
    .side { flex-direction: row; flex-wrap: wrap; align-items: center; align-self: stretch; justify-content: space-between; }
  }
</style>
