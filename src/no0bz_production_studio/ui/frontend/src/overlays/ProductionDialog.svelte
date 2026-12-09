<script>
  // Freigegebene Bilder in ein Produktionsprojekt kopieren: erst Vorschau (schreibt nichts), dann ausdruecklich kopieren.
  import { onMount } from "svelte";
  import { api, explain, post } from "../lib/api.js";
  import { baseName } from "../lib/labels.js";
  import { loadResults } from "../lib/store.svelte.js";
  import { toast } from "../lib/ui.svelte.js";
  import Dialog from "../components/Dialog.svelte";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";

  const MAX = 500;
  let { items, onclose } = $props();
  let projects = $state.raw([]);
  let loaded = $state(false);
  let pid = $state("");
  let opt = $state({ include_meta: true, include_references: true, include_real_photos: false });
  let plan = $state.raw(null);
  let result = $state.raw(null);
  let busy = $state("");
  let error = $state("");
  const approved = $derived(items.filter((r) => r.status === "approved").length);
  const usable = $derived(projects.filter((p) => p.connected));
  const KIND = { approved: "Bilder", meta: "Begleitdaten", scene: "Szenen", reference: "Referenzen" };
  const ACT = { copy: "neu", skip: "schon vorhanden", conflict: "Konflikt (neuer Name)" };

  onMount(async () => {
    try {
      projects = (await api("/api/production")).projects;
      // Bewusst keine Vorauswahl: das Zielprojekt waehlt der Benutzer selbst, damit nichts versehentlich im falschen Projekt landet.
    } catch (e) {
      error = explain(e);
    }
    loaded = true;
  });

  const body = () => ({ id: pid, paths: items.map((r) => r.path), ...opt });
  $effect(() => {
    // Jede Aenderung der Auswahl macht die Vorschau ungueltig.
    pid;
    opt.include_meta;
    opt.include_references;
    opt.include_real_photos;
    plan = null;
  });

  async function preview() {
    busy = "plan";
    error = "";
    try {
      plan = await post("/api/production/plan", body());
    } catch (e) {
      error = explain(e);
    }
    busy = "";
  }
  async function apply() {
    busy = "apply";
    error = "";
    try {
      result = await post("/api/production/apply", { ...body(), confirm: true, plan_id: plan.plan_id });
      loadResults().catch(() => {});
      toast("Bereitgestellt.");
    } catch (e) {
      error = explain(e);
      plan = null; // Stand hat sich geaendert: Vorschau neu erstellen
    }
    busy = "";
  }
  const byKind = (p) => Object.entries(Object.groupBy(p.actions, (a) => a.kind));
  const close = () => !busy && onclose();
</script>

<Dialog label="In Produktionsprojekt bereitstellen" onclose={close}>
  <div class="stack">
    <h2>In Produktionsprojekt bereitstellen</h2>
    {#if result}
      <Mark icon="check" tone="ok" label={`${result.copied} kopiert, ${result.skipped} schon vorhanden${result.conflicts ? `, ${result.conflicts} unter neuem Namen` : ""}`} />
      {#if result.failed.length}
        <Note tone="warn">{result.failed.length} Datei(en) wurden nicht kopiert, nichts wurde überschrieben.</Note>
        <dl class="facts">{#each result.failed as f}<dt class="mono">{f.dest}</dt><dd>{f.reason}</dd>{/each}</dl>
      {/if}
      <p class="muted small">Die Zuordnung steht im Manifest des Projekts und bei jedem Bild unter „Produktion“.</p>
      <div class="row buttons"><button type="button" class="btn primary" onclick={onclose}>Fertig</button></div>
    {:else if !loaded}
      <p class="muted">Wird geladen …</p>
    {:else if !usable.length}
      <Note tone="warn">Es ist noch kein verbundenes Produktionsprojekt eingetragen. Das erledigst du unter <a href="#/einstellungen?abschnitt=produktion" onclick={onclose}>Einstellungen, Produktion</a>.</Note>
      <div class="row buttons"><button type="button" class="btn" onclick={onclose}>Schließen</button></div>
    {:else}
      <p>Freigegeben: {approved} von {items.length}. Nur freigegebene Bilder werden kopiert; nichts wird gelöscht oder überschrieben.</p>
      <label class="field"><span>Produktionsprojekt</span>
        <select bind:value={pid}><option value="" disabled>Bitte Projekt wählen …</option>{#each usable as p (p.id)}<option value={p.id}>{p.name}</option>{/each}</select>
      </label>
      <label class="check"><input type="checkbox" bind:checked={opt.include_meta} />Begleitdaten und Szenenbeschreibung mitkopieren (Prompt, Format, Seed; ohne lokale Pfade)</label>
      <label class="check"><input type="checkbox" bind:checked={opt.include_references} />Benutzte Referenzen mitkopieren</label>
      {#if opt.include_references}
        <label class="check"><input type="checkbox" bind:checked={opt.include_real_photos} />Auch Fotos realer Personen als Referenz mitkopieren (sonst nur erfundene Figuren)</label>
      {/if}
      {#if items.length > MAX}<Note tone="warn">Höchstens {MAX} Bilder auf einmal. Grenze die Auswahl mit den Filtern ein.</Note>{/if}
      {#if error}<Note tone="bad">{error}</Note>{/if}

      {#if plan}
        <div class="plan stack">
          <b>Vorschau (es wurde noch nichts kopiert)</b>
          <div class="row">
            <Mark icon="check" tone="ok" label={`${plan.counts.copy} neu`} />
            <Mark icon="minus" label={`${plan.counts.skip} schon vorhanden`} />
            {#if plan.counts.conflict}<Mark icon="alert" tone="warn" label={`${plan.counts.conflict} Konflikt`} />{/if}
          </div>
          {#each byKind(plan) as [kind, list]}
            <details open={kind === "approved"}>
              <summary>{KIND[kind] || kind}: {list.length}</summary>
              <dl class="facts">{#each list as a}<dt class="mono" title={a.dest}>{baseName(a.dest)}</dt><dd>{ACT[a.action]}</dd>{/each}</dl>
            </details>
          {/each}
          {#if plan.counts.conflict}<Note tone="warn">Bei einem Konflikt gibt es im Projekt schon eine gleichnamige Datei mit anderem Inhalt. Sie bleibt unverändert, die neue Datei bekommt einen Zähler im Namen.</Note>{/if}
          {#each plan.notes as n}<Note>{n}</Note>{/each}
          {#if plan.skipped_items.length}
            <details><summary>{plan.skipped_items.length} Bild(er) übersprungen</summary>
              <dl class="facts">{#each plan.skipped_items as s}<dt class="mono" title={s.path}>{baseName(s.path)}</dt><dd>{s.reason}</dd>{/each}</dl>
            </details>
          {/if}
        </div>
      {/if}

      <div class="row buttons">
        <button type="button" class="btn" disabled={!!busy} onclick={onclose}>Abbrechen</button>
        {#if !plan}
          <button type="button" class="btn primary" disabled={!!busy || !approved || !pid || items.length > MAX} onclick={preview}>{busy === "plan" ? "Prüft …" : "Vorschau anzeigen"}</button>
        {:else}
          <button type="button" class="btn primary" disabled={!!busy || plan.counts.copy + plan.counts.conflict === 0} onclick={apply}><Icon name="upload" size={16} />{busy === "apply" ? "Kopiert …" : `Jetzt kopieren (${plan.counts.copy + plan.counts.conflict})`}</button>
        {/if}
      </div>
    {/if}
  </div>
</Dialog>

<style>
  .buttons { justify-content: flex-end; }
  .plan { padding: 12px; border: 1px solid var(--line); border-radius: var(--r); }
</style>
