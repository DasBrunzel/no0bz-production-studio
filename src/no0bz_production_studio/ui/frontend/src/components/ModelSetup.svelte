<script>
  // Einrichtung der Bilderkennung. Der Download startet nur durch Klick auf den Knopf.
  import { api, explain, post } from "../lib/api.js";
  import { num } from "../lib/labels.js";
  import Icon from "../components/Icon.svelte";
  import Note from "../components/Note.svelte";

  let { onready } = $props();
  let s = $state.raw(null);
  let error = $state("");
  let sending = $state(false);
  let timer;
  const p = $derived(s?.progress || {});

  async function load() {
    clearTimeout(timer);
    try {
      s = await api("/api/classify/status");
      error = "";
      if (s.ready) onready();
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
      await post("/api/classify/setup", { confirm: true });
      // Der Download laeuft im Hintergrund an; erst danach ist der Status aussagekraeftig.
      await new Promise((r) => setTimeout(r, 1000));
      await load();
    } catch (e) {
      error = e.message;
    }
    sending = false;
  }
</script>

<div class="stack setup">
  {#if error}<Note tone="bad">{error}</Note>{/if}
  {#if !s}
    {#if error}<div><button type="button" class="btn" onclick={load}><Icon name="reload" />Erneut versuchen</button></div>{:else}<p class="muted">Wird geprüft …</p>{/if}
  {:else}
    <p>Die Erkennung schlägt für jedes Bild Kategorie und Gruppe vor. Sie läuft auf deinem Rechner, deine Bilder werden nicht hochgeladen.</p>
    {#if !s.libs}
      <Note tone="warn">Es fehlen Python-Pakete. Installiere sie in der Umgebung des Studios (.venv) und starte es danach neu:</Note>
      <pre>pip install -r requirements-classify.txt</pre>
    {/if}
    {#if s.downloading}
      <div class="stack">
        <p role="status">Modell wird geladen{p.steps ? `: Datei ${p.step} von ${p.steps}` : " …"}</p>
        <progress max={p.total_mb || 1} value={p.total_mb ? p.done_mb : undefined}></progress>
        {#if p.file}<p class="muted small"><span class="mono">{p.file}</span>, {num(p.done_mb)}{p.total_mb ? ` von ${num(p.total_mb)}` : ""} MB. Du kannst das Fenster schließen, der Download läuft weiter.</p>{/if}
      </div>
    {:else if !s.models}
      {#if s.error}<Note tone="bad">{s.error}</Note>{/if}
      <div><button type="button" class="btn primary" disabled={sending} onclick={setup}><Icon name="down" size={16} />Bilderkennung einrichten (ca. 150 MB Download von huggingface.co)</button></div>
      <p class="muted small">{s.model}</p>
    {/if}
    {#if !s.downloading}<div><button type="button" class="btn" onclick={load}><Icon name="reload" size={16} />Erneut prüfen</button></div>{/if}
  {/if}
</div>

<style>
  .setup { max-width: 64ch; }
  .setup .btn { white-space: normal; text-align: left; }
  pre { margin: 0; padding: 12px 14px; border-radius: var(--r); background: var(--bg); font: 12.5px/1.5 var(--mono); overflow-x: auto; }
  progress { width: 100%; height: 8px; accent-color: var(--accent); }
</style>
