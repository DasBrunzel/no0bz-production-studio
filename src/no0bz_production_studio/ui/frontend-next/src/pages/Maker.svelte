<script>
  // Requisiten und Orte erzeugen: ohne Personen, ohne Erwachsenen-Inhalt. Fertige Bilder legt man ueber „Als Referenz ablegen“ in die Kartei.
  import { onMount } from "svelte";
  import { post } from "@lib/api.js";
  import { usable } from "@lib/labels.js";
  import { moduleList } from "@lib/modules.svelte.js";
  import { store, watch } from "@lib/store.svelte.js";
  import { fail, toast } from "@lib/ui.svelte.js";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Note from "../ui/Note.svelte";
  import Page from "../ui/Page.svelte";
  import Select from "../ui/Select.svelte";
  import Textarea from "../ui/Textarea.svelte";
  import JobPanel from "../generate/JobPanel.svelte";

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

<Page title="{what} erzeugen" max="max-w-3xl">
  <p class="text-muted">{mod?.description}</p>
  {#if !workflow}
    <Note tone="warn">Es ist kein Workflow für Text-zu-Bild verfügbar (FLUX.2 Klein). Prüfe unter System die Modelle.</Note>
  {/if}
  <Field label="Beschreibung (Englisch funktioniert am besten)">
    <Textarea rows="4" bind:value={text} placeholder={moduleId === "props" ? "weathered brass lantern with a cracked glass" : "abandoned subway platform at night, flickering neon sign"} />
  </Field>
  <div class="grid grid-cols-3 gap-3 max-md:grid-cols-1">
    <Field label="Name"><Input bind:value={name} placeholder={moduleId === "props" ? "requisit" : "ort"} /></Field>
    <Field label="Format">
      <Select bind:value={fmt}>{#each store.formats.ratios as r (r.id)}<option value={r.id}>{r.label}</option>{/each}</Select>
    </Field>
    <Field label="Anzahl Bilder">
      <Select bind:value={count}>{#each [1, 2, 3, 4] as n}<option value={n}>{n}</option>{/each}</Select>
    </Field>
  </div>
  <details>
    <summary class="cursor-pointer py-1 hover:text-accent">So wird dein Text ergänzt</summary>
    <p class="mt-2 font-mono text-[12.5px] text-muted">{mod?.prompt_template}</p>
  </details>
  <div>
    <Button variant="primary" disabled={!workflow || busy || !text.trim()} onclick={start}>
      {running ? "In Warteschlange legen" : `${count} ${count === 1 ? "Bild" : "Bilder"} erzeugen`}
    </Button>
  </div>
  <p class="text-[12.5px] text-muted">Gefällt dir ein Bild, öffne es und wähle „Als Referenz ablegen“ (Kategorie {what}). Freigabe und Ablehnung bleiben bei dir.</p>
  {#if store.job.state !== "idle"}<JobPanel />{/if}
</Page>
