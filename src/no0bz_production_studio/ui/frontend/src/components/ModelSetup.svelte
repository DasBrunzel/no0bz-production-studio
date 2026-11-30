<script>
  // Einrichtung eines lokalen Modells. Der Download startet nur durch Klick auf den Knopf.
  import { api, explain, post } from "../lib/api.js";
  import { num } from "../lib/labels.js";
  import Icon from "./Icon.svelte";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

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

<div class="stack setup">
  {#if error}<Note tone="bad">{error}</Note>{/if}
  {#if !s}
    {#if error}<div><button type="button" class="btn" onclick={load}><Icon name="reload" />Erneut versuchen</button></div>{:else}<p class="muted">Wird geprüft …</p>{/if}
  {:else}
    {#if intro}<p>{k.text}</p>{/if}
    {#if s.ready}
      <Mark icon="check" tone="ok" label="Eingerichtet" />
      <p class="muted small">{s.model}</p>
    {/if}
    {#if !s.libs}
      <Note tone="warn">Es fehlen Python-Pakete. Installiere sie in der Umgebung des Studios (.venv) und starte es danach neu:</Note>
      <pre>pip install -r {k.packages || "requirements-classify.txt"}</pre>
    {/if}
    {#if s.downloading}
      <div class="stack">
        <p role="status">Modell wird geladen{p.steps ? `: Datei ${p.step} von ${p.steps}` : " …"}</p>
        <progress max={p.total_mb || 1} value={p.total_mb ? p.done_mb : undefined}></progress>
        {#if p.file}<p class="muted small"><span class="mono">{p.file}</span>, {num(p.done_mb)}{p.total_mb ? ` von ${num(p.total_mb)}` : ""} MB. Der Download läuft weiter, auch wenn du die Ansicht verlässt.</p>{/if}
      </div>
    {:else if !s.models}
      {#if s.error}<Note tone="bad">{s.error}</Note>{/if}
      <div><button type="button" class="btn primary" disabled={sending} onclick={setup}><Icon name="down" size={16} />{k.name} einrichten ({k.size} Download von {k.source || "huggingface.co"})</button></div>
      <p class="muted small">{s.model}</p>
    {/if}
    {#if !s.downloading && !s.ready}<div><button type="button" class="btn" onclick={load}><Icon name="reload" size={16} />Erneut prüfen</button></div>{/if}
  {/if}
</div>

<style>
  .setup { max-width: 64ch; }
  .setup .btn { white-space: normal; text-align: left; }
  pre { margin: 0; padding: 12px 14px; border-radius: var(--r); background: var(--bg); font: 12.5px/1.5 var(--mono); overflow-x: auto; }
  progress { width: 100%; height: 8px; accent-color: var(--accent); }
</style>
