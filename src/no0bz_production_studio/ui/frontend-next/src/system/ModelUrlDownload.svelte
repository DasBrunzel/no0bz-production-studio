<script>
  // Eigene Hugging-Face-Adresse laden (nur .safetensors/.gguf, keine Pruefsumme). Startet erst nach der Rueckfrage.
  import { onMount } from "svelte";
  import { api, explain } from "@lib/api.js";
  import { dl, startDownload } from "@lib/downloads.svelte.js";
  import { fail } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Note from "../ui/Note.svelte";
  import Select from "../ui/Select.svelte";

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

<div class="flex flex-col gap-3">
  <h3 class="text-[15px] font-semibold">Eigene Adresse laden</h3>
  {#if error}
    <Note tone="warn">{error}</Note>
  {:else if info}
    <p class="text-[12.5px] text-muted">Datei-Link von huggingface.co einfügen (Rechtsklick auf „Download“ bei der Datei, Link kopieren). Erlaubt sind {info.extensions.join(", ")}. Es gibt keine Prüfsumme, nichts wird überschrieben.</p>
    <form class="flex flex-col gap-3" onsubmit={(e) => { e.preventDefault(); confirming = true; }}>
      <Field label="Adresse">
        <Input class="font-mono" spellcheck="false" autocapitalize="off" placeholder="https://huggingface.co/BENUTZER/REPO/resolve/main/DATEI.safetensors" bind:value={url} oninput={() => (confirming = false)} />
      </Field>
      <Field label="Zielordner in ComfyUI/models">
        <Select bind:value={folder} onchange={() => (confirming = false)}>{#each info.folders as f (f)}<option value={f}>{f}</option>{/each}</Select>
      </Field>
      {#if url.trim() && !okUrl}<Note tone="warn">Das ist kein Datei-Link von huggingface.co (er braucht „/resolve/…“ oder „/blob/…“).</Note>
      {:else if okUrl && !okExt}<Note tone="warn">Dieses Dateiformat wird über eigene Adressen nicht geladen.</Note>{/if}
      {#if !confirming}
        <div><Button type="submit" disabled={!okUrl || !okExt || running}><Icon name="download" size={16} />Herunterladen …</Button></div>
      {:else}
        <Note tone="warn">Lade <b class="font-mono">{file}</b> nach <span class="font-mono">models/{folder}</span>? Prüfe vorher die Lizenz des Modells.</Note>
        <div class="flex gap-2">
          <Button variant="primary" disabled={busy} onclick={go}><Icon name="download" size={16} />{busy ? "Wird gestartet …" : "Ja, jetzt laden"}</Button>
          <Button variant="ghost" disabled={busy} onclick={() => (confirming = false)}>Abbrechen</Button>
        </div>
      {/if}
      {#if running}<p class="text-[12.5px] text-muted">Es läuft schon ein Download. Der Fortschritt steht im Katalog.</p>{/if}
    </form>
  {:else}
    <p class="text-muted">Wird geladen …</p>
  {/if}
</div>
