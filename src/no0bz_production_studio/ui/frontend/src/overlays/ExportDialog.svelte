<script>
  // Kopiert nur freigegebene Ergebnisse; das prueft auch das Backend (only_approved).
  import { post } from "../lib/api.js";
  import { baseName } from "../lib/labels.js";
  import { toast } from "../lib/ui.svelte.js";
  import Dialog from "../components/Dialog.svelte";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";

  const MAX = 500;
  let { items, onclose } = $props();
  let name = $state("export");
  let busy = $state(false);
  let error = $state("");
  let result = $state.raw(null);
  const approved = $derived(items.filter((r) => r.status === "approved").length);

  async function submit(e) {
    e.preventDefault();
    busy = true;
    error = "";
    try {
      result = await post("/api/export", { paths: items.map((r) => r.path), name: name.trim(), only_approved: true });
    } catch (err) {
      error = err.message;
    }
    busy = false;
  }
  async function copyPath() {
    try {
      await navigator.clipboard.writeText(result.folder);
      toast("Pfad kopiert.");
    } catch {
      toast("Kopieren ging nicht. Markiere den Pfad von Hand.", true);
    }
  }
  const close = () => !busy && onclose();
</script>

<Dialog label="Freigegebene exportieren" onclose={close}>
  {#if result}
    <div class="stack">
      <h2>Export</h2>
      {#if result.folder}
        <Mark icon="check" tone="ok" label={result.copied.length === 1 ? "1 Bild kopiert" : `${result.copied.length} Bilder kopiert`} />
        <div class="prose mono">{result.folder}</div>
        <div><button type="button" class="btn" onclick={copyPath}>Pfad kopieren</button></div>
      {:else}
        <Note tone="warn">Es wurde nichts kopiert.</Note>
      {/if}
      {#if result.skipped.length}
        <details open={!result.folder}>
          <summary>{result.skipped.length} übersprungen</summary>
          <dl class="facts">{#each result.skipped as s}<dt class="mono" title={s.path}>{baseName(s.path)}</dt><dd>{s.reason}</dd>{/each}</dl>
        </details>
      {/if}
      <div class="row buttons"><button type="button" class="btn primary" onclick={close}>Fertig</button></div>
    </div>
  {:else}
    <form class="stack" onsubmit={submit}>
      <h2>Freigegebene exportieren</h2>
      <p>Freigegeben: {approved} von {items.length}. Nur freigegebene Bilder werden kopiert.</p>
      <label class="field"><span>Name</span><input class="input" required bind:value={name} /><small class="muted">Der Ordner heißt dann Datum_Name und liegt im Ergebnisordner unter _export.</small></label>
      <Note>Mitkopiert werden Begleitdaten und Freigabe-Notiz. Darin stehen Prompt, Notizen und Dateipfade deines Rechners. Gib diese Dateien nur weiter, wenn du das möchtest.</Note>
      {#if items.length > MAX}<Note tone="warn">Höchstens {MAX} Bilder auf einmal. Grenze die Auswahl mit den Filtern ein.</Note>{/if}
      {#if error}<Note tone="bad">{error}</Note>{/if}
      <div class="row buttons">
        <button type="button" class="btn" disabled={busy} onclick={close}>Abbrechen</button>
        <button class="btn primary" disabled={busy || !approved || !name.trim() || items.length > MAX}><Icon name="upload" size={16} />{busy ? "Kopiert …" : `Exportieren (${approved})`}</button>
      </div>
    </form>
  {/if}
</Dialog>

<style>
  .buttons { justify-content: flex-end; }
</style>
