<script>
  // Pfade und Ports aus config/local.toml; gespeichert wird nur, was sich geaendert hat.
  import { onMount } from "svelte";
  import { api, explain, post, put } from "../lib/api.js";
  import { dl, watchDownload } from "../lib/downloads.svelte.js";
  import { store } from "../lib/store.svelte.js";
  import { ask, fail, mayLeave, toast, unsaved } from "../lib/ui.svelte.js";
  import Dialog from "./Dialog.svelte";
  import Icon from "./Icon.svelte";
  import Note from "./Note.svelte";

  let saved = $state.raw(null);
  let form = $state(null);
  let createDirs = $state(false);
  let error = $state("");
  let saving = $state(false);
  let restarting = $state(""); // "" | "wait" | "failed"
  let nextId = 0;

  function take(c) {
    saved = c;
    form = { ...c, reference_dirs: c.reference_dirs.map((path) => ({ id: nextId++, path })) };
  }
  const values = $derived(form && { ...form, reference_dirs: form.reference_dirs.map((d) => d.path.trim()).filter(Boolean) });
  const changes = $derived(
    saved ? Object.fromEntries(Object.keys(saved).map((k) => [k, typeof values[k] === "string" ? values[k].trim() : values[k]]).filter(([k, v]) => JSON.stringify(v) !== JSON.stringify(saved[k]))) : {}
  );
  const dirty = $derived(Object.keys(changes).length > 0);

  $effect(() => {
    unsaved.config = dirty;
    return () => (unsaved.config = false);
  });

  async function load() {
    error = "";
    try {
      const { restart_needed, ...c } = await api("/api/config");
      take(c);
    } catch (e) {
      error = explain(e);
    }
  }
  onMount(load);

  async function save(e) {
    e.preventDefault();
    saving = true;
    error = "";
    try {
      const { restart_needed, ...c } = await put("/api/config", { ...changes, create_dirs: createDirs });
      take(c);
      createDirs = false;
      if (restart_needed) store.restartNeeded = true;
      toast("Gespeichert. Gilt nach dem Neustart.");
    } catch (err) {
      error = explain(err);
    }
    saving = false;
  }

  const jobsOpen = $derived(store.job.state === "running" || store.queue.queued.length > 0);
  const downloading = $derived(dl.job.state === "running");

  async function restart() {
    if (!(await mayLeave())) return;
    await watchDownload().catch(() => {}); // auch Downloads aus einem anderen Fenster beachten
    if (dl.job.state === "running") return;
    const ok = await ask({
      title: "Oberfläche neu starten?",
      text: "Die Seite lädt danach neu. Nicht abgeschickte Eingaben unter „Erzeugen“ gehen verloren." +
        " ComfyUI bleibt davon unberührt.",
      confirm: "Neu starten",
    });
    if (!ok) return;
    try {
      await post("/api/restart", { confirm: true });
    } catch (e) {
      return fail(e);
    }
    restarting = "wait";
    waitForServer();
  }

  // Nach einer Portaenderung antwortet der Server unter einer anderen Adresse. Ein Bild laedt auch von dort.
  const reachable = (origin) =>
    new Promise((done) => {
      const img = new Image();
      const stop = setTimeout(() => done(false), 2000);
      img.onload = () => (clearTimeout(stop), done(true));
      img.onerror = () => (clearTimeout(stop), done(false));
      img.src = `${origin}/favicon.svg?t=${Date.now()}`;
    });

  async function waitForServer() {
    const pause = (ms) => new Promise((r) => setTimeout(r, ms));
    const here = location.origin;
    const there = `${location.protocol}//${location.hostname}:${saved.ui_port}`;
    await pause(3000); // der alte Prozess antwortet noch kurz
    for (const end = Date.now() + 60000; Date.now() < end; await pause(700)) {
      if (there !== here && (await reachable(there))) return location.replace(`${there}/alt/#/einstellungen`);
      try {
        if ((await fetch("/api/status", { cache: "no-store" })).ok) return location.reload();
      } catch {}
    }
    restarting = "failed";
  }
</script>

<div class="stack">
  {#if store.restartNeeded}
    <Note tone="warn">Gespeicherte Änderungen gelten erst nach einem Neustart.</Note>
  {/if}
  {#if !form}
    {#if error}
      <Note tone="warn">{error}</Note>
      <div><button type="button" class="btn" onclick={load}><Icon name="reload" size={16} />Erneut laden</button></div>
    {:else}<p class="muted">Wird geladen …</p>{/if}
  {:else}
    <form class="stack" onsubmit={save}>
      <label class="field"><span>ComfyUI-Ordner (mit main.py)</span><input class="input mono" spellcheck="false" bind:value={form.comfy_dir} /></label>
      <div class="form-grid">
        <label class="field"><span>ComfyUI-Host</span>
          <select bind:value={form.comfy_host}>
            <option value="127.0.0.1">127.0.0.1</option><option value="localhost">localhost</option>
            {#if !["127.0.0.1", "localhost"].includes(saved.comfy_host)}<option value={saved.comfy_host} disabled>{saved.comfy_host} (nicht erlaubt)</option>{/if}
          </select>
        </label>
        <label class="field"><span>ComfyUI-Port</span><input class="input mono" type="number" min="1024" max="65535" step="1" required bind:value={form.comfy_port} /></label>
      </div>
      <label class="field"><span>Ergebnisordner</span><input class="input mono" spellcheck="false" placeholder="leer = Standardordner studio_data" bind:value={form.data_dir} /></label>

      <fieldset class="stack dirs">
        <legend>Referenzordner</legend>
        {#each form.reference_dirs as d, i (d.id)}
          <div class="dir">
            <input class="input mono" spellcheck="false" aria-label="Referenzordner {i + 1}" placeholder="Vollständiger Pfad" bind:value={d.path} />
            <button type="button" class="btn quiet icon" aria-label="Referenzordner {i + 1} aus der Liste nehmen" title="Aus der Liste nehmen" onclick={() => form.reference_dirs.splice(i, 1)}><Icon name="x" size={16} /></button>
          </div>
        {/each}
        <div><button type="button" class="btn" disabled={form.reference_dirs.length >= 20} onclick={() => form.reference_dirs.push({ id: nextId++, path: "" })}><Icon name="plus" size={16} />Ordner hinzufügen</button></div>
        <p class="muted small">Entfernen nimmt nur den Eintrag heraus, der Ordner bleibt erhalten. Kategorien ergeben sich aus dem Ordnernamen: „ort…“ für Orte, „requ…“ für Requisiten, alles andere für Charaktere.</p>
        {#if changes.reference_dirs && saved.reference_dirs.some((p, i) => changes.reference_dirs[i] !== p)}
          <Note tone="warn">Dadurch ändert sich die Nummerierung der Ordner. Gespeicherte Gesichtszuordnungen können danach auf eine falsche oder fehlende Karte zeigen. Neue Ordner kannst du gefahrlos am Ende anfügen.</Note>
        {/if}
      </fieldset>

      <div class="form-grid">
        <label class="field"><span>NAS-Ordner (optional, nur zum Lesen)</span><input class="input mono" spellcheck="false" bind:value={form.nas_assets_dir} /></label>
        <label class="field"><span>Port der Oberfläche</span><input class="input mono" type="number" min="1024" max="65535" step="1" required bind:value={form.ui_port} /></label>
      </div>
      <label class="check"><input type="checkbox" bind:checked={createDirs} /><span>Fehlende Ordner anlegen<small>Gilt für Ergebnis- und Referenzordner</small></span></label>
      {#if error}<Note tone="bad">{error}</Note>{/if}
      <div class="row">
        <button class="btn" class:primary={dirty} disabled={saving || !dirty}>Speichern</button>
        {#if dirty}<button type="button" class="btn quiet" disabled={saving} onclick={() => { take(saved); error = ""; }}>Zurücksetzen</button>{/if}
      </div>
    </form>
    <div class="row">
      <button type="button" class="btn" class:primary={store.restartNeeded && !dirty} disabled={saving || jobsOpen || downloading} onclick={restart}><Icon name="reload" size={16} />Oberfläche neu starten</button>
      {#if jobsOpen}<span class="muted small">Geht erst, wenn kein Auftrag läuft oder wartet.</span>{:else if downloading}<span class="muted small">Geht erst, wenn der Modell-Download beendet ist. Ein Neustart würde ihn abbrechen.</span>{/if}
    </div>
  {/if}
</div>

{#if restarting}
  <Dialog label="Neustart" onclose={() => { if (restarting === "failed") restarting = ""; }}>
    <div class="stack" role="status">
      {#if restarting === "wait"}
        <h2>Das Studio startet neu</h2>
        <progress aria-label="Neustart läuft"></progress>
        <p class="muted">Die Seite lädt gleich von selbst neu.</p>
      {:else}
        <h2>Das Studio antwortet nicht</h2>
        <p>Starte es von Hand mit <span class="mono">scripts/linux/start.sh</span> oder <span class="mono">scripts/windows/start.ps1</span>. Die vorherigen Einstellungen stehen in <span class="mono">config/local.toml.bak</span>.</p>
        <div class="row">
          <button type="button" class="btn primary" onclick={() => { restarting = "wait"; waitForServer(); }}>Weiter warten</button>
          <button type="button" class="btn" onclick={() => (restarting = "")}>Schließen</button>
        </div>
      {/if}
    </div>
  </Dialog>
{/if}

<style>
  .dirs { gap: 8px; }
  .dirs legend { margin-bottom: 5px; padding: 0; font-size: 12.5px; color: var(--muted); }
  .dir { display: flex; gap: 6px; }
  progress { width: 100%; height: 6px; accent-color: var(--accent); }
</style>
