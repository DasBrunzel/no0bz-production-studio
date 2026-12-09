<script>
  // Einrichtung eines lokalen Modells. Der Download startet nur durch Klick auf den Knopf.
  import { api, explain, post } from "@lib/api.js";
  import { num } from "@lib/labels.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Pre from "../ui/Pre.svelte";
  import Progress from "../ui/Progress.svelte";

  const KINDS = {
    classify: { name: "Bilderkennung", size: "ca. 150 MB", text: "Die Erkennung schlägt für jedes Bild Kategorie und Gruppe vor. Sie läuft auf deinem Rechner, deine Bilder werden nicht hochgeladen." },
    translate: { name: "Übersetzer", size: "ca. 105 MB", text: "Übersetzt Szenenbeschreibungen vom Deutschen ins Englische. Das läuft auf deinem Rechner, dein Text wird nicht hochgeladen." },
    faces: { name: "Gesichtsvergleich", size: "ca. 280 MB", source: "der InsightFace-Quelle", text: "Vergleicht Gesichter mit deinen Referenzen. Das läuft auf deinem Rechner, deine Bilder werden nicht hochgeladen.", packages: "requirements-qc.txt" },
  };

  // kind: "classify", "translate" oder "faces"; intro: Erklaerung mit anzeigen
  let { kind, onready, intro = true } = $props();
  const k = $derived(KINDS[kind]);
  let s = $state.raw(null);
  let error = $state("");
  let sending = $state(false);
  let timer;
  const p = $derived(s?.progress || {});

  async function load() {
    clearTimeout(timer);
    try {
      const r = await api(`/api/${kind}/status`);
      s = { ...r, libs: r.libs ?? r.package };
      error = "";
      if (s.ready) onready?.();
      else if (s.downloading) timer = setTimeout(load, 1000);
    } catch (e) {
      error = explain(e);
      if (s?.downloading) timer = setTimeout(load, 4000);
    }
  }
  $effect(() => {
    load();
    return () => clearTimeout(timer);
  });

  async function setup() {
    sending = true;
    try {
      await post(`/api/${kind}/setup`, { confirm: true });
      // Der Download laeuft im Hintergrund an; erst danach ist der Status aussagekraeftig.
      await new Promise((r) => setTimeout(r, 1000));
      await load();
    } catch (e) {
      error = explain(e);
    }
    sending = false;
  }
</script>

<div class="flex max-w-[64ch] flex-col gap-4">
  {#if error}<Note tone="bad">{error}</Note>{/if}
  {#if !s}
    {#if error}<div><Button onclick={load}><Icon name="reload" size={16} />Erneut versuchen</Button></div>{:else}<p class="text-muted">Wird geprüft …</p>{/if}
  {:else}
    {#if intro}<p>{k.text}</p>{/if}
    {#if s.ready}
      <Mark icon="check" tone="ok" label="Eingerichtet" />
      <p class="text-[12.5px] text-muted">{s.model}</p>
    {/if}
    {#if !s.libs}
      <Note tone="warn">Es fehlen Python-Pakete. Installiere sie in der Umgebung des Studios (.venv) und starte es danach neu:</Note>
      <Pre>pip install -r {k.packages || "requirements-classify.txt"}</Pre>
    {/if}
    {#if s.downloading}
      <div class="flex flex-col gap-2">
        <p role="status">Modell wird geladen{p.steps ? `: Datei ${p.step} von ${p.steps}` : " …"}</p>
        <Progress max={p.total_mb || 1} value={p.total_mb ? p.done_mb : undefined} />
        {#if p.file}<p class="text-[12.5px] text-muted"><span class="font-mono">{p.file}</span>, {num(p.done_mb)}{p.total_mb ? ` von ${num(p.total_mb)}` : ""} MB. Der Download läuft weiter, auch wenn du die Ansicht verlässt.</p>{/if}
      </div>
    {:else if !s.models}
      {#if s.error}<Note tone="bad">{s.error}</Note>{/if}
      <div><Button variant="primary" class="!h-auto !whitespace-normal py-2.5 text-left" disabled={sending} onclick={setup}><Icon name="down" size={16} />{k.name} einrichten ({k.size} Download von {k.source || "huggingface.co"})</Button></div>
      <p class="text-[12.5px] text-muted">{s.model}</p>
    {/if}
    {#if !s.downloading && !s.ready}<div><Button onclick={load}><Icon name="reload" size={16} />Erneut prüfen</Button></div>{/if}
  {/if}
</div>
