<script>
  // Text-zu-Bild mit Modell- und LoRA-Wahl: Requisiten und Orte (ohne Personen, ohne Erwachsenen-Inhalt) und der freie T2I-Generator.
  // Fertige Bilder legt man ueber „Als Referenz ablegen“ in die Kartei.
  import { onMount } from "svelte";
  import { post } from "@lib/api.js";
  import { moduleList } from "@lib/modules.svelte.js";
  import { store, watch } from "@lib/store.svelte.js";
  import { availableModels, pickWorkflow } from "@lib/t2i.js";
  import { fail, toast } from "@lib/ui.svelte.js";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Note from "../ui/Note.svelte";
  import Page from "../ui/Page.svelte";
  import Select from "../ui/Select.svelte";
  import Textarea from "../ui/Textarea.svelte";
  import JobPanel from "../generate/JobPanel.svelte";
  import LoraPicker from "../generate/LoraPicker.svelte";

  const KINDS = {
    props: { title: "Requisit erzeugen", what: "Requisit", project: "requisiten", name: "requisit", placeholder: "weathered brass lantern with a cracked glass" },
    locations: { title: "Ort erzeugen", what: "Ort", project: "orte", name: "ort", placeholder: "abandoned subway platform at night, flickering neon sign" },
    t2i: { title: "Text zu Bild", what: "", project: "t2i", name: "bild", placeholder: "a lighthouse on a cliff at dusk, dramatic clouds, cinematic photo" },
  };

  let { moduleId } = $props();
  const mod = $derived(moduleList().find((m) => m.id === moduleId));
  const kind = $derived(KINDS[moduleId] || KINDS.t2i);
  // eigener Zustand (nicht das Formular der Seite Erzeugen): Text, LoRA-Auswahl, Lizenz-Schalter
  const st = $state({ scene: "", loras: [], commercial: false });
  let count = $state(2);
  let fmt = $state("");
  let name = $state("");
  let modelId = $state("");
  let busy = $state(false);
  const models = $derived(availableModels(store.workflows));
  const model = $derived(models.find((m) => m.id === modelId) || models[0]);
  const workflow = $derived(pickWorkflow(model, st.loras));
  const running = $derived(store.job.state === "running");
  // mit aktiver Stil-LoRA nutzt der Server die Stil-Vorlage des Moduls (falls vorhanden)
  const styleOn = $derived(st.loras.some((l) => l.enabled && l.type === "style" && Number(l.strength) !== 0));
  const template = $derived((styleOn && mod?.style_prompt_template) || mod?.prompt_template);

  onMount(() => {
    fmt = mod?.default_format || "16:9";
    const def = mod?.default_engine;
    if (def) modelId = def;
  });
  async function start() {
    busy = true;
    try {
      const body = {
        scene: st.scene, refs: [], fmt, engine: workflow.engine, workflow_id: workflow.id, count,
        project: kind.project, name: name.trim() || kind.name, module: moduleId, quality: "standard",
        loras: workflow.lora_slot ? st.loras.filter((l) => l.enabled).map((l) => ({ file: l.file, strength: Number(l.strength), enabled: true })) : [],
        commercial: st.commercial,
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

<Page title={kind.title} max="max-w-3xl">
  <p class="text-muted">{mod?.description}</p>
  {#if !models.length}
    <Note tone="warn">Es ist kein Text-zu-Bild-Workflow verfügbar. Prüfe unter System die Modelle.</Note>
  {/if}
  <Field label="Beschreibung (Englisch funktioniert am besten)">
    <Textarea rows="4" bind:value={st.scene} placeholder={kind.placeholder} />
  </Field>
  <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
    <Field label="Modell">
      <Select value={model?.id} onchange={(e) => (modelId = e.currentTarget.value)}>
        {#each models as m (m.id)}<option value={m.id}>{m.label}</option>{/each}
      </Select>
    </Field>
    <Field label="Name"><Input bind:value={name} placeholder={kind.name} /></Field>
    <Field label="Format">
      <Select bind:value={fmt}>{#each store.formats.ratios as r (r.id)}<option value={r.id}>{r.label}</option>{/each}</Select>
    </Field>
    <Field label="Anzahl Bilder">
      <Select bind:value={count}>{#each [1, 2, 3, 4] as n}<option value={n}>{n}</option>{/each}</Select>
    </Field>
  </div>
  {#if model?.hint}<p class="text-[12.5px] text-muted">{model.hint}</p>{/if}
  {#if model?.loraWf}
    {#key model.loraWf.id}
      <LoraPicker workflowId={model.loraWf.id} target={st} preselect={false} />
    {/key}
  {:else if model}
    <p class="text-[12.5px] text-muted">Für dieses Modell gibt es keine frei wählbaren LoRAs.</p>
  {/if}
  {#if workflow}<p class="text-[12.5px] text-muted">Workflow: <span class="font-mono">{workflow.id}</span></p>{/if}
  {#if template}
    <details>
      <summary class="cursor-pointer py-1 hover:text-accent">So wird dein Text ergänzt{styleOn && mod?.style_prompt_template ? " (Stil-Vorlage, weil eine Stil-LoRA aktiv ist)" : ""}</summary>
      <p class="mt-2 font-mono text-[12.5px] text-muted">{template}</p>
    </details>
  {/if}
  <div>
    <Button variant="primary" disabled={!workflow || busy || !st.scene.trim()} onclick={start}>
      {running ? "In Warteschlange legen" : `${count} ${count === 1 ? "Bild" : "Bilder"} erzeugen`}
    </Button>
  </div>
  {#if kind.what}
    <p class="text-[12.5px] text-muted">Gefällt dir ein Bild, öffne es und wähle „Als Referenz ablegen“ (Kategorie {kind.what}). Freigabe und Ablehnung bleiben bei dir.</p>
  {:else}
    <p class="text-[12.5px] text-muted">Die Bilder landen in der Galerie (Projekt „t2i“). Freigabe und Ablehnung bleiben bei dir.</p>
  {/if}
  {#if store.job.state !== "idle"}<JobPanel />{/if}
</Page>
