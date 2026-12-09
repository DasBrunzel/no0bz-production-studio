<script>
  import { api, explain } from "@lib/api.js";
  import { cancelDownload, dl, watchDownload } from "@lib/downloads.svelte.js";
  import { duration, fileSize, host, num } from "@lib/labels.js";
  import { fail } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Checkbox from "../ui/Checkbox.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Progress from "../ui/Progress.svelte";
  import DownloadDialog from "./DownloadDialog.svelte";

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

<div class="flex flex-col gap-4">
  <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
    <h3 class="text-[15px] font-semibold">Download-Katalog</h3>
    <Button variant="ghost" size="sm" disabled={loading} onclick={load}><Icon name="reload" size={16} />{loading ? "Lädt …" : "Neu laden"}</Button>
  </div>

  {#if job.state !== "idle"}
    <div class="flex flex-col gap-2.5 rounded-2xl border border-line bg-surface p-4">
      <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <div class="min-w-0 [overflow-wrap:anywhere]">
          <b class="font-mono text-[12.5px]">{job.file}</b>
          <p class="text-[12.5px] text-muted" role="status">
            {#if running}{dl.cancelling ? "Wird abgebrochen …" : part === 1 ? "Wird geprüft …" : "Wird heruntergeladen"}
            {:else if job.state === "done"}Fertig{job.elapsed != null ? ` nach ${duration(job.elapsed)}` : ""}
            {:else if job.state === "cancelled"}Abgebrochen, die angefangene Datei wurde gelöscht
            {:else}Fehlgeschlagen{/if}
          </p>
        </div>
        {#if running}
          <Button disabled={dl.cancelling} onclick={cancelDownload}><Icon name="stop" size={16} />Abbrechen</Button>
        {:else if job.state === "done"}
          {#if job.sha256_ok}<Mark icon="check" tone="ok" label="Prüfsumme stimmt" />{:else}<Mark icon="alert" tone="warn" label="ohne Prüfsumme" />{/if}
        {/if}
      </div>
      {#if running}
        <Progress label="Fortschritt des Downloads" value={part ?? undefined} />
        <p class="flex flex-wrap gap-x-5 gap-y-1 tabular-nums">
          <span>{mb(job.done)}{job.total ? ` von ${mb(job.total)}` : ""} MB{part != null ? ` (${Math.floor(part * 100)} %)` : ""}</span>
          <span>{job.speed_mb_s > 0 ? `${num(job.speed_mb_s)} MB/s` : "Geschwindigkeit wird gemessen"}</span>
          {#if rest != null}<span>noch etwa {duration(rest)}</span>{/if}
        </p>
        <p class="text-[12.5px] text-muted">Der Download läuft weiter, auch wenn du die Seite verlässt. Das Studio darf dabei nicht beendet oder neu gestartet werden.</p>
      {/if}
      {#if job.state === "error"}<Note tone="bad">{job.error || "Unbekannter Fehler."}</Note>{/if}
    </div>
  {/if}

  {#if notice}<Note tone="warn">{notice}</Note>{/if}
  {#if error}<Note tone="warn">{error}</Note>{/if}

  {#if data}
    <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
      <p>
        <b>{installed} von {models.length} installiert</b>{#if installed < models.length}, fehlend ca. {num(data.missing_gb)} GB{/if}
        {#if manualMissing || unknownSize}
          <span class="text-[12.5px] text-muted">(ohne {[manualMissing && `${manualMissing} von Hand zu ladende`, unknownSize && `${unknownSize} mit unbekannter Größe`].filter(Boolean).join(" und ")})</span>
        {/if}
      </p>
      <Checkbox bind:checked={onlyMissing} label="Nur fehlende" />
    </div>
    {#if !data.comfy_dir}
      <Note tone="warn">Es ist kein ComfyUI-Ordner eingetragen. Deshalb ist unklar, welche Modelle schon da sind, und Downloads sind gesperrt. <a class="underline" href="#/einstellungen?abschnitt=pfade">Ordner eintragen</a></Note>
    {/if}

    <ul class="m-0 list-none p-0">
      {#each list as m (m.file)}
        {@const own = running && job.file === m.file}
        <li class="flex items-start justify-between gap-6 border-t border-line py-3.5 max-md:flex-col max-md:gap-2.5">
          <div class="flex min-w-0 flex-col gap-1 [overflow-wrap:anywhere]">
            <b class="font-mono text-[12.5px]">{m.file}</b>
            <p class="text-[12.5px] text-muted">
              Ordner <span class="font-mono">{m.folder}</span>, {fileSize(m.size_mb)}, Lizenz: {m.license || "nicht angegeben"}
              {#if host(m.page)}<a class="ml-1.5 inline-flex items-center gap-1 text-fg underline" href={m.page} target="_blank" rel="noopener noreferrer">{host(m.page)}<Icon name="external" size={12} /></a>{/if}
            </p>
            {#if m.workflows?.length}
              <details class="text-[12.5px]">
                <summary class="inline-block cursor-pointer py-0.5">{m.workflows.length === 1 ? "1 Workflow" : `${m.workflows.length} Workflows`}</summary>
                <p class="font-mono">{m.workflows.join(", ")}</p>
              </details>
            {/if}
            {#if m.installed_path}<p class="font-mono text-[11.5px] text-muted">{m.installed_path}</p>{/if}
            {#if m.note}<Note tone={m.size_matches === false ? "warn" : ""}>{m.note}</Note>{/if}
          </div>
          <div class="flex flex-none flex-col items-end gap-2.5 max-md:flex-row max-md:flex-wrap max-md:items-center max-md:justify-between max-md:self-stretch">
            {#if own}<Mark icon="pending" tone="warn" label="wird geladen" />{:else}<Mark {...status(m)} />{/if}
            {#if !m.installed && !m.manual}
              <Button disabled={running || loading || !data.comfy_dir} onclick={() => ask(m)}><Icon name="download" size={16} />Herunterladen …</Button>
            {:else if !m.installed}
              <span class="text-[12.5px] text-muted">nur von Hand</span>
            {/if}
          </div>
        </li>
      {:else}
        <li><Mark icon="check" tone="ok" label="Es fehlt kein Modell." /></li>
      {/each}
    </ul>
  {:else if loading}
    <p class="text-muted">Wird geladen …</p>
  {/if}
</div>

{#if asking}
  <DownloadDialog model={asking} comfyDir={data.comfy_dir} target={targetDir(asking)} onchanged={changed} onclose={() => (asking = null)} />
{/if}
