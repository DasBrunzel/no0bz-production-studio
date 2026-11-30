<script>
  // Requisiten und Orte erzeugen: ohne Personen, ohne Erwachsenen-Inhalt. Fertige Bilder legt man ueber „Als Referenz ablegen“ in die Kartei.
  import { onMount } from "svelte";
  import { post } from "../lib/api.js";
  import { usable } from "../lib/labels.js";
  import { moduleList } from "../lib/modules.svelte.js";
  import { store, watch } from "../lib/store.svelte.js";
  import { fail, toast } from "../lib/ui.svelte.js";
  import JobPanel from "../components/JobPanel.svelte";
  import Note from "../components/Note.svelte";

  let { moduleId } = $props();
  const mod = $derived(moduleList().find((m) => m.id === moduleId));
  const what = $derived(moduleId === "props" ? "Requisit" : "Ort");
  let text = $state("");
  let count = $state(2);
  let fmt = $state("");
  let name = $state("");
  let busy = $state(false);
  const workflow = $derived(["flux2_9b.text_to_image", "flux2.text_to_image"].map((id) => store.workflows.find((w) => w.id === id)).find((w) => w && usable(w)));
  const running = $derived(store.job.state === "running");

  onMount(() => {
    fmt = mod?.default_format || "16:9";
  });
  async function start() {
    busy = true;
    try {
      const body = {
        scene: text, refs: [], fmt, engine: workflow.engine, workflow_id: workflow.id, count,
        project: moduleId === "props" ? "requisiten" : "orte", name: name.trim() || (moduleId === "props" ? "requisit" : "ort"),
        module: moduleId, quality: "standard",
      };
      const r = await post("/api/generate", body);
      toast(r.state === "queued" ? `In der Warteschlange auf Platz ${r.position}.` : "Auftrag gestartet.");
      await watch();
    } catch (e) {
      fail(e);
    }
    busy = false;
  }
</script>

<header class="toolbar"><h1>{what} erzeugen</h1></header>

<div class="page stack">
  <p class="muted">{mod?.description}</p>
  {#if !workflow}
    <Note tone="warn">Es ist kein Workflow für Text-zu-Bild verfügbar (FLUX.2 Klein). Prüfe unter System die Modelle.</Note>
  {/if}
  <label class="field"><span>Beschreibung (Englisch funktioniert am besten)</span>
    <textarea rows="4" bind:value={text} placeholder={moduleId === "props" ? "weathered brass lantern with a cracked glass" : "abandoned subway platform at night, flickering neon sign"}></textarea>
  </label>
  <div class="form-grid">
    <label class="field"><span>Name</span><input class="input" bind:value={name} placeholder={moduleId === "props" ? "requisit" : "ort"} /></label>
    <label class="field"><span>Format</span>
      <select bind:value={fmt}>{#each store.formats.ratios as r (r.id)}<option value={r.id}>{r.label}</option>{/each}</select>
    </label>
    <label class="field"><span>Anzahl Bilder</span>
      <select bind:value={count}>{#each [1, 2, 3, 4] as n}<option value={n}>{n}</option>{/each}</select>
    </label>
  </div>
  <details>
    <summary>So wird dein Text ergänzt</summary>
    <p class="prose mono small">{mod?.prompt_template}</p>
  </details>
  <div>
    <button type="button" class="btn primary" disabled={!workflow || busy || !text.trim()} onclick={start}>
      {running ? "In Warteschlange legen" : `${count} ${count === 1 ? "Bild" : "Bilder"} erzeugen`}
    </button>
  </div>
  <p class="muted small">Gefällt dir ein Bild, öffne es und wähle „Als Referenz ablegen“ (Kategorie {what}). Freigabe und Ablehnung bleiben bei dir.</p>
  {#if store.job.state !== "idle"}<JobPanel />{/if}
</div>

<style>
  .page { max-width: 760px; }
</style>
