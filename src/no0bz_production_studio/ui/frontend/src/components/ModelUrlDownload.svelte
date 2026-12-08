<script>
  // Eigene Hugging-Face-Adresse laden (nur .safetensors/.gguf, keine Pruefsumme). Startet erst nach der Rueckfrage.
  import { onMount } from "svelte";
  import { api, explain } from "../lib/api.js";
  import { dl, startDownload } from "../lib/downloads.svelte.js";
  import { fail } from "../lib/ui.svelte.js";
  import Icon from "./Icon.svelte";
  import Note from "./Note.svelte";

  let info = $state.raw(null);
  let url = $state("");
  let folder = $state("loras");
  let confirming = $state(false);
  let busy = $state(false);
  let error = $state("");

  onMount(async () => {
    try {
      info = await api("/api/models/custom-folders");
    } catch (e) {
      error = explain(e);
    }
  });

  const running = $derived(dl.job.state === "running");
  const file = $derived(decodeURIComponent((url.split("?")[0].split("/").pop() || "").trim()));
  const okUrl = $derived(/^https:\/\/(huggingface\.co|hf\.co)\/[^/]+\/[^/]+\/(resolve|blob)\/.+/.test(url.trim()));
  const okExt = $derived(!!info && info.extensions.some((x) => file.toLowerCase().endsWith(x)));

  async function go() {
    busy = true;
    try {
      await startDownload({ url: url.trim(), folder });
      confirming = false;
      url = "";
    } catch (e) {
      fail(e);
    }
    busy = false;
  }
</script>

<div class="stack">
  <h3>Eigene Adresse laden</h3>
  {#if error}
    <Note tone="warn">{error}</Note>
  {:else if info}
    <p class="muted small">Datei-Link von huggingface.co einfügen (Rechtsklick auf „Download“ bei der Datei, Link kopieren). Erlaubt sind {info.extensions.join(", ")}. Es gibt keine Prüfsumme, nichts wird überschrieben.</p>
    <form class="stack" onsubmit={(e) => { e.preventDefault(); confirming = true; }}>
      <label class="field"><span>Adresse</span>
        <input class="input mono" spellcheck="false" autocapitalize="off" placeholder="https://huggingface.co/BENUTZER/REPO/resolve/main/DATEI.safetensors" bind:value={url} oninput={() => (confirming = false)} />
      </label>
      <label class="field"><span>Zielordner in ComfyUI/models</span>
        <select bind:value={folder} onchange={() => (confirming = false)}>{#each info.folders as f (f)}<option value={f}>{f}</option>{/each}</select>
      </label>
      {#if url.trim() && !okUrl}<Note tone="warn">Das ist kein Datei-Link von huggingface.co (er braucht „/resolve/…“ oder „/blob/…“).</Note>
      {:else if okUrl && !okExt}<Note tone="warn">Dieses Dateiformat wird über eigene Adressen nicht geladen.</Note>{/if}
      {#if !confirming}
        <div><button class="btn" disabled={!okUrl || !okExt || running}><Icon name="download" size={16} />Herunterladen …</button></div>
      {:else}
        <Note tone="warn">Lade <b class="mono">{file}</b> nach <span class="mono">models/{folder}</span>? Prüfe vorher die Lizenz des Modells.</Note>
        <div class="row">
          <button type="button" class="btn primary" disabled={busy} onclick={go}><Icon name="download" size={16} />{busy ? "Wird gestartet …" : "Ja, jetzt laden"}</button>
          <button type="button" class="btn quiet" disabled={busy} onclick={() => (confirming = false)}>Abbrechen</button>
        </div>
      {/if}
      {#if running}<p class="muted small">Es läuft schon ein Download. Der Fortschritt steht im Katalog.</p>{/if}
    </form>
  {:else}
    <p class="muted">Wird geladen …</p>
  {/if}
</div>
