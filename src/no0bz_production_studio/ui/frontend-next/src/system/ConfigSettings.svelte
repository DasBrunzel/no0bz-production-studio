<script>
  // Pfade und Ports aus config/local.toml; gespeichert wird nur, was sich geaendert hat.
  import { onMount } from "svelte";
  import { api, explain, post, put } from "@lib/api.js";
  import { dl, watchDownload } from "@lib/downloads.svelte.js";
  import { store } from "@lib/store.svelte.js";
  import { ask, fail, mayLeave, toast, unsaved } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Checkbox from "../ui/Checkbox.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Note from "../ui/Note.svelte";
  import Progress from "../ui/Progress.svelte";
  import Select from "../ui/Select.svelte";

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
      if (there !== here && (await reachable(there))) return location.replace(`${there}/next/#/einstellungen`);
      try {
        if ((await fetch("/api/status", { cache: "no-store" })).ok) return location.reload();
      } catch {}
    }
    restarting = "failed";
  }
  const mono = "font-mono";
</script>

<div class="flex flex-col gap-4">
  {#if store.restartNeeded}
    <Note tone="warn">Gespeicherte Änderungen gelten erst nach einem Neustart.</Note>
  {/if}
  {#if !form}
    {#if error}
      <Note tone="warn">{error}</Note>
      <div><Button onclick={load}><Icon name="reload" size={16} />Erneut laden</Button></div>
    {:else}<p class="text-muted">Wird geladen …</p>{/if}
  {:else}
    <form class="flex flex-col gap-4" onsubmit={save}>
      <Field label="ComfyUI-Ordner (mit main.py)"><Input class={mono} spellcheck="false" bind:value={form.comfy_dir} /></Field>
      <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
        <Field label="ComfyUI-Host">
          <Select bind:value={form.comfy_host}>
            <option value="127.0.0.1">127.0.0.1</option><option value="localhost">localhost</option>
            {#if !["127.0.0.1", "localhost"].includes(saved.comfy_host)}<option value={saved.comfy_host} disabled>{saved.comfy_host} (nicht erlaubt)</option>{/if}
          </Select>
        </Field>
        <Field label="ComfyUI-Port"><Input class={mono} type="number" min="1024" max="65535" step="1" required bind:value={form.comfy_port} /></Field>
      </div>
      <Field label="Ergebnisordner"><Input class={mono} spellcheck="false" placeholder="leer = Standardordner studio_data" bind:value={form.data_dir} /></Field>

      <fieldset class="m-0 flex min-w-0 flex-col gap-2 border-0 p-0">
        <legend class="mb-1.5 p-0 text-[13px] text-muted">Referenzordner</legend>
        {#each form.reference_dirs as d, i (d.id)}
          <div class="flex gap-1.5">
            <Input class={mono} spellcheck="false" aria-label="Referenzordner {i + 1}" placeholder="Vollständiger Pfad" bind:value={d.path} />
            <Button variant="ghost" size="icon" aria-label="Referenzordner {i + 1} aus der Liste nehmen" title="Aus der Liste nehmen" onclick={() => form.reference_dirs.splice(i, 1)}><Icon name="x" size={16} /></Button>
          </div>
        {/each}
        <div><Button disabled={form.reference_dirs.length >= 20} onclick={() => form.reference_dirs.push({ id: nextId++, path: "" })}><Icon name="plus" size={16} />Ordner hinzufügen</Button></div>
        <p class="text-[12.5px] text-muted">Entfernen nimmt nur den Eintrag heraus, der Ordner bleibt erhalten. Kategorien ergeben sich aus dem Ordnernamen: „ort…“ für Orte, „requ…“ für Requisiten, alles andere für Charaktere.</p>
        {#if changes.reference_dirs && saved.reference_dirs.some((p, i) => changes.reference_dirs[i] !== p)}
          <Note tone="warn">Dadurch ändert sich die Nummerierung der Ordner. Gespeicherte Gesichtszuordnungen können danach auf eine falsche oder fehlende Karte zeigen. Neue Ordner kannst du gefahrlos am Ende anfügen.</Note>
        {/if}
      </fieldset>

      <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
        <Field label="NAS-Ordner (optional, nur zum Lesen)"><Input class={mono} spellcheck="false" bind:value={form.nas_assets_dir} /></Field>
        <Field label="Port der Oberfläche"><Input class={mono} type="number" min="1024" max="65535" step="1" required bind:value={form.ui_port} /></Field>
      </div>
      <Checkbox bind:checked={createDirs} label="Fehlende Ordner anlegen" hint="Gilt für Ergebnis- und Referenzordner" />
      {#if error}<Note tone="bad">{error}</Note>{/if}
      <div class="flex gap-2">
        <Button type="submit" variant={dirty ? "primary" : "secondary"} disabled={saving || !dirty}>Speichern</Button>
        {#if dirty}<Button variant="ghost" disabled={saving} onclick={() => { take(saved); error = ""; }}>Zurücksetzen</Button>{/if}
      </div>
    </form>
    <div class="flex flex-wrap items-center gap-3">
      <Button variant={store.restartNeeded && !dirty ? "primary" : "secondary"} disabled={saving || jobsOpen || downloading} onclick={restart}><Icon name="reload" size={16} />Oberfläche neu starten</Button>
      {#if jobsOpen}<span class="text-[12.5px] text-muted">Geht erst, wenn kein Auftrag läuft oder wartet.</span>{:else if downloading}<span class="text-[12.5px] text-muted">Geht erst, wenn der Modell-Download beendet ist. Ein Neustart würde ihn abbrechen.</span>{/if}
    </div>
  {/if}
</div>

{#if restarting}
  <Dialog label="Neustart" onclose={() => { if (restarting === "failed") restarting = ""; }}>
    <div class="flex flex-col gap-4" role="status">
      {#if restarting === "wait"}
        <h2 class="text-lg font-semibold tracking-tight">Das Studio startet neu</h2>
        <Progress label="Neustart läuft" />
        <p class="text-muted">Die Seite lädt gleich von selbst neu.</p>
      {:else}
        <h2 class="text-lg font-semibold tracking-tight">Das Studio antwortet nicht</h2>
        <p>Starte es von Hand mit <span class="font-mono">scripts/linux/start.sh</span> oder <span class="font-mono">scripts/windows/start.ps1</span>. Die vorherigen Einstellungen stehen in <span class="font-mono">config/local.toml.bak</span>.</p>
        <div class="flex gap-2">
          <Button variant="primary" onclick={() => { restarting = "wait"; waitForServer(); }}>Weiter warten</Button>
          <Button onclick={() => (restarting = "")}>Schließen</Button>
        </div>
      {/if}
    </div>
  </Dialog>
{/if}
