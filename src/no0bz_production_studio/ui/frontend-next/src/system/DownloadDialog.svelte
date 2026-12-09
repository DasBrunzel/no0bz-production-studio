<script>
  // Letzte Pruefung vor dem Download. Er startet nur mit dem Knopf hier.
  import { api } from "@lib/api.js";
  import { fileSize, host } from "@lib/labels.js";
  import { startDownload } from "@lib/downloads.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Facts from "../ui/Facts.svelte";
  import Note from "../ui/Note.svelte";

  let { model, comfyDir, target, onchanged, onclose } = $props();
  let busy = $state(false);
  let error = $state("");

  async function start() {
    busy = true;
    error = "";
    try {
      // Die Datei kann inzwischen da sein, oder Quelle und Ziel haben sich geaendert.
      const now = await api("/api/models/catalog");
      const m = now.models.find((x) => x.file === model.file);
      const same = m && !m.installed && !m.manual && now.comfy_dir === comfyDir &&
        ["url", "folder", "size_mb", "sha256", "license"].every((k) => m[k] === model[k]);
      if (!same) return onchanged(now);
      await startDownload(model.file);
      onclose();
    } catch (e) {
      error = e.message;
    }
    busy = false;
  }
  const close = () => !busy && onclose();
</script>

<Dialog label="Modell herunterladen" onclose={close}>
  <div class="flex flex-col gap-4">
    <h2 class="text-lg font-semibold tracking-tight">Modell herunterladen?</h2>
    <Facts>
      <dt>Datei</dt><dd class="font-mono text-[12.5px]">{model.file}</dd>
      <dt>Größe</dt><dd>{fileSize(model.size_mb)}</dd>
      <dt>Quelle</dt><dd>{host(model.url) || "unbekannt"}</dd>
      <dt>Zielordner</dt><dd class="font-mono text-[12.5px]">{target}</dd>
      <dt>Lizenz</dt><dd>{model.license || "nicht angegeben"}</dd>
    </Facts>
    {#if model.note}<Note>{model.note}</Note>{/if}
    <Note tone="warn">Prüfe vorher, ob du das Modell mit dieser Lizenz so nutzen darfst, wie du es vorhast.</Note>
    <p class="text-[12.5px] text-muted">
      {model.sha256 ? "Nach dem Laden wird die Prüfsumme geprüft. Stimmt sie nicht, wird die Datei verworfen." : "Für diese Datei gibt es keine Prüfsumme, sie kann nicht überprüft werden."}
      Vorhandene Dateien werden nicht überschrieben.
    </p>
    {#if error}<Note tone="bad">{error}</Note>{/if}
    <div class="flex justify-end gap-2">
      <Button disabled={busy} onclick={close}>Abbrechen</Button>
      <Button variant="primary" disabled={busy} onclick={start}><Icon name="download" size={16} />{busy ? "Wird gestartet …" : `Herunterladen (${fileSize(model.size_mb)})`}</Button>
    </div>
  </div>
</Dialog>
