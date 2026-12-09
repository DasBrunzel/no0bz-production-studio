<script>
  // Freigegebene Bilder in ein Produktionsprojekt kopieren: erst Vorschau (schreibt nichts), dann ausdruecklich kopieren.
  import { onMount } from "svelte";
  import { api, explain, post } from "@lib/api.js";
  import { baseName } from "@lib/labels.js";
  import { loadResults } from "@lib/store.svelte.js";
  import { toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Checkbox from "../ui/Checkbox.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Facts from "../ui/Facts.svelte";
  import Field from "../ui/Field.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Select from "../ui/Select.svelte";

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
  const mono = "font-mono text-[12.5px]";
</script>

<Dialog label="In Produktionsprojekt bereitstellen" onclose={close}>
  <div class="flex flex-col gap-4">
    <h2 class="text-lg font-semibold tracking-tight">In Produktionsprojekt bereitstellen</h2>
    {#if result}
      <Mark icon="check" tone="ok" label={`${result.copied} kopiert, ${result.skipped} schon vorhanden${result.conflicts ? `, ${result.conflicts} unter neuem Namen` : ""}`} />
      {#if result.failed.length}
        <Note tone="warn">{result.failed.length} Datei(en) wurden nicht kopiert, nichts wurde überschrieben.</Note>
        <Facts>{#each result.failed as f}<dt class={mono}>{f.dest}</dt><dd>{f.reason}</dd>{/each}</Facts>
      {/if}
      <p class="text-[12.5px] text-muted">Die Zuordnung steht im Manifest des Projekts und bei jedem Bild unter „Produktion“.</p>
      <div class="flex justify-end"><Button variant="primary" onclick={onclose}>Fertig</Button></div>
    {:else if !loaded}
      <p class="text-muted">Wird geladen …</p>
    {:else if !usable.length}
      <Note tone="warn">Es ist noch kein verbundenes Produktionsprojekt eingetragen. Das erledigst du unter <a class="underline" href="#/einstellungen?abschnitt=produktion" onclick={onclose}>Einstellungen, Produktion</a>.</Note>
      <div class="flex justify-end"><Button onclick={onclose}>Schließen</Button></div>
    {:else}
      <p>Freigegeben: {approved} von {items.length}. Nur freigegebene Bilder werden kopiert; nichts wird gelöscht oder überschrieben.</p>
      <Field label="Produktionsprojekt">
        <Select bind:value={pid}><option value="" disabled>Bitte Projekt wählen …</option>{#each usable as p (p.id)}<option value={p.id}>{p.name}</option>{/each}</Select>
      </Field>
      <div>
        <Checkbox bind:checked={opt.include_meta} label="Begleitdaten und Szenenbeschreibung mitkopieren (Prompt, Format, Seed; ohne lokale Pfade)" />
        <Checkbox bind:checked={opt.include_references} label="Benutzte Referenzen mitkopieren" />
        {#if opt.include_references}
          <Checkbox bind:checked={opt.include_real_photos} label="Auch Fotos realer Personen als Referenz mitkopieren (sonst nur erfundene Figuren)" />
        {/if}
      </div>
      {#if items.length > MAX}<Note tone="warn">Höchstens {MAX} Bilder auf einmal. Grenze die Auswahl mit den Filtern ein.</Note>{/if}
      {#if error}<Note tone="bad">{error}</Note>{/if}

      {#if plan}
        <div class="flex flex-col gap-3 rounded-xl border border-line bg-bg/40 p-3.5">
          <b class="font-semibold">Vorschau (es wurde noch nichts kopiert)</b>
          <div class="flex flex-wrap gap-x-4 gap-y-1">
            <Mark icon="check" tone="ok" label={`${plan.counts.copy} neu`} />
            <Mark icon="minus" label={`${plan.counts.skip} schon vorhanden`} />
            {#if plan.counts.conflict}<Mark icon="alert" tone="warn" label={`${plan.counts.conflict} Konflikt`} />{/if}
          </div>
          {#each byKind(plan) as [kind, list]}
            <details open={kind === "approved"}>
              <summary class="cursor-pointer py-1 hover:text-accent">{KIND[kind] || kind}: {list.length}</summary>
              <Facts class="mt-2">{#each list as a}<dt class={mono} title={a.dest}>{baseName(a.dest)}</dt><dd>{ACT[a.action]}</dd>{/each}</Facts>
            </details>
          {/each}
          {#if plan.counts.conflict}<Note tone="warn">Bei einem Konflikt gibt es im Projekt schon eine gleichnamige Datei mit anderem Inhalt. Sie bleibt unverändert, die neue Datei bekommt einen Zähler im Namen.</Note>{/if}
          {#each plan.notes as n}<Note>{n}</Note>{/each}
          {#if plan.skipped_items.length}
            <details>
              <summary class="cursor-pointer py-1 hover:text-accent">{plan.skipped_items.length} Bild(er) übersprungen</summary>
              <Facts class="mt-2">{#each plan.skipped_items as s}<dt class={mono} title={s.path}>{baseName(s.path)}</dt><dd>{s.reason}</dd>{/each}</Facts>
            </details>
          {/if}
        </div>
      {/if}

      <div class="flex justify-end gap-2">
        <Button disabled={!!busy} onclick={onclose}>Abbrechen</Button>
        {#if !plan}
          <Button variant="primary" disabled={!!busy || !approved || !pid || items.length > MAX} onclick={preview}>{busy === "plan" ? "Prüft …" : "Vorschau anzeigen"}</Button>
        {:else}
          <Button variant="primary" disabled={!!busy || plan.counts.copy + plan.counts.conflict === 0} onclick={apply}><Icon name="upload" size={16} />{busy === "apply" ? "Kopiert …" : `Jetzt kopieren (${plan.counts.copy + plan.counts.conflict})`}</Button>
        {/if}
      </div>
    {/if}
  </div>
</Dialog>
