<script>
  // Kopiert nur freigegebene Ergebnisse; das prueft auch das Backend (only_approved).
  import { post } from "@lib/api.js";
  import { baseName } from "@lib/labels.js";
  import { toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Facts from "../ui/Facts.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";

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
    <div class="flex flex-col gap-4">
      <h2 class="text-lg font-semibold tracking-tight">Export</h2>
      {#if result.folder}
        <Mark icon="check" tone="ok" label={result.copied.length === 1 ? "1 Bild kopiert" : `${result.copied.length} Bilder kopiert`} />
        <div class="rounded-xl bg-bg p-3 font-mono text-[12.5px] [overflow-wrap:anywhere]">{result.folder}</div>
        <div><Button onclick={copyPath}>Pfad kopieren</Button></div>
      {:else}
        <Note tone="warn">Es wurde nichts kopiert.</Note>
      {/if}
      {#if result.skipped.length}
        <details open={!result.folder}>
          <summary class="cursor-pointer py-1 hover:text-accent">{result.skipped.length} übersprungen</summary>
          <Facts class="mt-2">{#each result.skipped as s}<dt class="font-mono text-[12.5px]" title={s.path}>{baseName(s.path)}</dt><dd>{s.reason}</dd>{/each}</Facts>
        </details>
      {/if}
      <div class="flex justify-end"><Button variant="primary" onclick={close}>Fertig</Button></div>
    </div>
  {:else}
    <form class="flex flex-col gap-4" onsubmit={submit}>
      <h2 class="text-lg font-semibold tracking-tight">Freigegebene exportieren</h2>
      <p>Freigegeben: {approved} von {items.length}. Nur freigegebene Bilder werden kopiert.</p>
      <Field label="Name" hint="Der Ordner heißt dann Datum_Name und liegt im Ergebnisordner unter _export."><Input required bind:value={name} /></Field>
      <Note>Mitkopiert werden Begleitdaten und Freigabe-Notiz. Darin stehen Prompt, Notizen und Dateipfade deines Rechners. Gib diese Dateien nur weiter, wenn du das möchtest.</Note>
      {#if items.length > MAX}<Note tone="warn">Höchstens {MAX} Bilder auf einmal. Grenze die Auswahl mit den Filtern ein.</Note>{/if}
      {#if error}<Note tone="bad">{error}</Note>{/if}
      <div class="flex justify-end gap-2">
        <Button disabled={busy} onclick={close}>Abbrechen</Button>
        <Button type="submit" variant="primary" disabled={busy || !approved || !name.trim() || items.length > MAX}><Icon name="upload" size={16} />{busy ? "Kopiert …" : `Exportieren (${approved})`}</Button>
      </div>
    </form>
  {/if}
</Dialog>
