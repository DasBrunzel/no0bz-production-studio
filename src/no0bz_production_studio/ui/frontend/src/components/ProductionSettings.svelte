<script>
  // Produktionsprojekte eintragen und verbinden. Im Projektordner wird nur reference_studio/ angelegt, nach ausdruecklicher Bestaetigung.
  import { onMount } from "svelte";
  import { api, explain, post } from "../lib/api.js";
  import { fail, toast } from "../lib/ui.svelte.js";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let projects = $state.raw([]);
  let loaded = $state(false);
  let form = $state({ id: "", name: "", root: "" });
  let busy = $state("");
  let error = $state("");
  let ask = $state(null); // { id, what: "connect" | "remove" }
  let archive = $state({ id: "", name: "archiv" });
  let archived = $state.raw(null);

  async function load() {
    try {
      projects = (await api("/api/production")).projects;
    } catch (e) {
      error = explain(e);
    }
    loaded = true;
  }
  onMount(load);

  async function run(key, fn) {
    busy = key;
    error = "";
    try {
      await fn();
    } catch (e) {
      error = explain(e);
      fail(e);
    }
    busy = "";
  }
  const register = (e) => {
    e.preventDefault();
    return run("register", async () => {
      projects = (await post("/api/production/register", { id: form.id.trim(), name: form.name.trim(), root: form.root.trim() })).projects;
      form = { id: "", name: "", root: "" };
      toast("Produktionsprojekt eingetragen. Verbinden legt erst den Ordner an.");
    });
  };
  const connect = (id) => run("connect:" + id, async () => {
    projects = (await post("/api/production/connect", { id, confirm: true })).projects;
    ask = null;
    toast("Ordner reference_studio angelegt.");
  });
  const remove = (id) => run("remove:" + id, async () => {
    projects = (await post("/api/production/unregister", { id })).projects;
    ask = null;
    toast("Eintrag entfernt. Dateien im Projekt bleiben.");
  });
  const makeArchive = (id) => run("archive:" + id, async () => {
    archived = await post("/api/production/archive", { id, name: archive.name.trim() || "archiv", confirm: true });
    await load();
  });
</script>

<div class="stack">
  {#if error}<Note tone="bad">{error}</Note>{/if}
  {#if !loaded}
    <p class="muted">Wird geladen …</p>
  {:else if !projects.length}
    <p class="muted">Noch kein Produktionsprojekt eingetragen.</p>
  {/if}

  {#each projects as p (p.id)}
    <div class="proj stack">
      <div class="row between">
        <b>{p.name}</b>
        <span class="muted small mono">{p.id}</span>
      </div>
      <div class="mono small" title={p.root}>{p.root}</div>
      {#if !p.root_exists}
        <Mark icon="alert" tone="bad" label="Ordner nicht gefunden" />
      {:else if p.connected}
        <Mark icon="check" tone="ok" label={`Verbunden, ${p.files} Datei${p.files === 1 ? "" : "en"} bereitgestellt`} />
      {:else}
        <Mark icon="pending" tone="warn" label="Eingetragen, noch nicht verbunden" />
      {/if}

      {#if ask?.id === p.id && ask.what === "connect"}
        <Note tone="warn">Es wird nur der Ordner <span class="mono">{p.root}/{p.studio_dir}</span> mit den Unterordnern references, scenes, generations, approved und exports angelegt. Sonst wird im Projekt nichts verändert.</Note>
        <div class="row">
          <button type="button" class="btn" disabled={!!busy} onclick={() => (ask = null)}>Abbrechen</button>
          <button type="button" class="btn primary" disabled={!!busy} onclick={() => connect(p.id)}>{busy === "connect:" + p.id ? "Legt an …" : "Ja, Ordner anlegen"}</button>
        </div>
      {:else if ask?.id === p.id && ask.what === "remove"}
        <Note>Nur der Eintrag wird entfernt. Der Ordner und alle bereitgestellten Dateien im Projekt bleiben unverändert.</Note>
        <div class="row">
          <button type="button" class="btn" disabled={!!busy} onclick={() => (ask = null)}>Abbrechen</button>
          <button type="button" class="btn danger" disabled={!!busy} onclick={() => remove(p.id)}>Eintrag entfernen</button>
        </div>
      {:else}
        <div class="row">
          {#if p.root_exists && !p.connected}<button type="button" class="btn" onclick={() => (ask = { id: p.id, what: "connect" })}>Verbinden</button>{/if}
          <button type="button" class="btn quiet" onclick={() => (ask = { id: p.id, what: "remove" })}>Eintrag entfernen</button>
        </div>
      {/if}

      {#if p.connected}
        <details onclick={() => (archive.id = p.id)}>
          <summary>Archiv erstellen</summary>
          <div class="stack inner">
            <p class="muted small">Packt alle bereitgestellten Bilder mit Begleitdaten und einer Liste in eine ZIP-Datei unter <span class="mono">exports/</span>. Nichts wird gelöscht oder verändert, eine vorhandene ZIP-Datei wird nie überschrieben.</p>
            <label class="field"><span>Name</span><input class="input" maxlength="60" bind:value={archive.name} /></label>
            <div><button type="button" class="btn" disabled={!!busy} onclick={() => makeArchive(p.id)}>{busy === "archive:" + p.id ? "Packt …" : "Archiv erstellen"}</button></div>
            {#if archived && archive.id === p.id}
              <Mark icon="check" tone="ok" label={`${archived.files} Datei(en) in ${archived.zip}`} />
              {#each archived.not_included as c}<Note tone="warn"><span class="mono">{c.file}</span>: {c.reason}</Note>{/each}
            {/if}
          </div>
        </details>
      {/if}
    </div>
  {/each}

  <form class="stack proj" onsubmit={register}>
    <b>Produktionsprojekt eintragen</b>
    <p class="muted small">Trägt nur den Ordner ein. Das Studio schreibt später ausschließlich in den Unterordner <span class="mono">reference_studio</span>, und nur nach deiner Bestätigung. Es kopiert nur und löscht oder überschreibt nie etwas.</p>
    <div class="form-grid">
      <label class="field"><span>Kurzname (a–z, 0–9, Bindestrich)</span><input class="input" required maxlength="40" placeholder="z. B. static-halo-07" bind:value={form.id} /></label>
      <label class="field"><span>Anzeigename</span><input class="input" maxlength="80" placeholder="z. B. Static Halo, Video 07" bind:value={form.name} /></label>
      <label class="field wide"><span>Ordner des Produktionsprojekts (absoluter Pfad)</span><input class="input mono" required placeholder="/pfad/zum/projekt" bind:value={form.root} /></label>
    </div>
    <div><button class="btn" disabled={!!busy || !form.id.trim() || !form.root.trim()}>{busy === "register" ? "Trägt ein …" : "Eintragen"}</button></div>
  </form>
</div>

<style>
  .proj { padding: 14px; border: 1px solid var(--line); border-radius: var(--r); }
  .between { justify-content: space-between; }
  .inner { padding-top: 8px; }
</style>
