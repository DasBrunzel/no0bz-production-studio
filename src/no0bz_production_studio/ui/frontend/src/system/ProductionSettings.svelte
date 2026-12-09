<script>
  // Produktionsprojekte eintragen und verbinden. Im Projektordner wird nur reference_studio/ angelegt, nach ausdruecklicher Bestaetigung.
  import { onMount } from "svelte";
  import { api, explain, post } from "@lib/api.js";
  import { fail, toast } from "@lib/ui.svelte.js";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";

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
  const box = "flex flex-col gap-3 rounded-2xl border border-line p-4";
  const small = "text-[12.5px] text-muted";
</script>

<div class="flex flex-col gap-4">
  {#if error}<Note tone="bad">{error}</Note>{/if}
  {#if !loaded}
    <p class="text-muted">Wird geladen …</p>
  {:else if !projects.length}
    <p class="text-muted">Noch kein Produktionsprojekt eingetragen.</p>
  {/if}

  {#each projects as p (p.id)}
    <div class={box}>
      <div class="flex items-center justify-between gap-2">
        <b>{p.name}</b>
        <span class="{small} font-mono">{p.id}</span>
      </div>
      <div class="font-mono text-[12.5px] [overflow-wrap:anywhere]" title={p.root}>{p.root}</div>
      <div>
        {#if !p.root_exists}
          <Mark icon="alert" tone="bad" label="Ordner nicht gefunden" />
        {:else if p.connected}
          <Mark icon="check" tone="ok" label={`Verbunden, ${p.files} Datei${p.files === 1 ? "" : "en"} bereitgestellt`} />
        {:else}
          <Mark icon="pending" tone="warn" label="Eingetragen, noch nicht verbunden" />
        {/if}
      </div>

      {#if ask?.id === p.id && ask.what === "connect"}
        <Note tone="warn">Es wird nur der Ordner <span class="font-mono">{p.root}/{p.studio_dir}</span> mit den Unterordnern references, scenes, generations, approved und exports angelegt. Sonst wird im Projekt nichts verändert.</Note>
        <div class="flex gap-2">
          <Button disabled={!!busy} onclick={() => (ask = null)}>Abbrechen</Button>
          <Button variant="primary" disabled={!!busy} onclick={() => connect(p.id)}>{busy === "connect:" + p.id ? "Legt an …" : "Ja, Ordner anlegen"}</Button>
        </div>
      {:else if ask?.id === p.id && ask.what === "remove"}
        <Note>Nur der Eintrag wird entfernt. Der Ordner und alle bereitgestellten Dateien im Projekt bleiben unverändert.</Note>
        <div class="flex gap-2">
          <Button disabled={!!busy} onclick={() => (ask = null)}>Abbrechen</Button>
          <Button variant="danger" disabled={!!busy} onclick={() => remove(p.id)}>Eintrag entfernen</Button>
        </div>
      {:else}
        <div class="flex gap-2">
          {#if p.root_exists && !p.connected}<Button onclick={() => (ask = { id: p.id, what: "connect" })}>Verbinden</Button>{/if}
          <Button variant="ghost" onclick={() => (ask = { id: p.id, what: "remove" })}>Eintrag entfernen</Button>
        </div>
      {/if}

      {#if p.connected}
        <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
        <details onclick={() => (archive.id = p.id)}>
          <summary class="cursor-pointer py-1">Archiv erstellen</summary>
          <div class="flex flex-col gap-3 pt-2">
            <p class={small}>Packt alle bereitgestellten Bilder mit Begleitdaten und einer Liste in eine ZIP-Datei unter <span class="font-mono">exports/</span>. Nichts wird gelöscht oder verändert, eine vorhandene ZIP-Datei wird nie überschrieben.</p>
            <Field label="Name"><Input maxlength="60" bind:value={archive.name} /></Field>
            <div><Button disabled={!!busy} onclick={() => makeArchive(p.id)}>{busy === "archive:" + p.id ? "Packt …" : "Archiv erstellen"}</Button></div>
            {#if archived && archive.id === p.id}
              <Mark icon="check" tone="ok" label={`${archived.files} Datei(en) in ${archived.zip}`} />
              {#each archived.not_included as c}<Note tone="warn"><span class="font-mono">{c.file}</span>: {c.reason}</Note>{/each}
            {/if}
          </div>
        </details>
      {/if}
    </div>
  {/each}

  <form class={box} onsubmit={register}>
    <b>Produktionsprojekt eintragen</b>
    <p class={small}>Trägt nur den Ordner ein. Das Studio schreibt später ausschließlich in den Unterordner <span class="font-mono">reference_studio</span>, und nur nach deiner Bestätigung. Es kopiert nur und löscht oder überschreibt nie etwas.</p>
    <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
      <Field label="Kurzname (a–z, 0–9, Bindestrich)"><Input required maxlength="40" placeholder="z. B. static-halo-07" bind:value={form.id} /></Field>
      <Field label="Anzeigename"><Input maxlength="80" placeholder="z. B. Static Halo, Video 07" bind:value={form.name} /></Field>
      <Field label="Ordner des Produktionsprojekts (absoluter Pfad)" class="col-span-2 max-md:col-span-1"><Input class="font-mono" required placeholder="/pfad/zum/projekt" bind:value={form.root} /></Field>
    </div>
    <div><Button type="submit" disabled={!!busy || !form.id.trim() || !form.root.trim()}>{busy === "register" ? "Trägt ein …" : "Eintragen"}</Button></div>
  </form>
</div>
