<script>
  import { AGE_HELP, ORIGIN_OPTIONS, ageMode, ageModeLabel } from "@lib/labels.js";
  import { post } from "@lib/api.js";
  import { openOverlay } from "@lib/router.svelte.js";
  import { categories, reloadLibrary } from "@lib/store.svelte.js";
  import { toast } from "@lib/ui.svelte.js";
  import Button from "../ui/Button.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Note from "../ui/Note.svelte";
  import Select from "../ui/Select.svelte";
  import Textarea from "../ui/Textarea.svelte";

  let { category = "", onclose } = $props();
  // svelte-ignore state_referenced_locally
  let card = $state({ name: "", category: categories().includes(category) ? category : "", role: "", age: "", origin: "", description: "" });
  const mode = $derived(ageMode(card.age));
  $effect(() => { if (mode === "minor" && card.origin === "real_photo") card.origin = ""; });
  let busy = $state(false);
  let error = $state("");

  async function submit(e) {
    e.preventDefault();
    busy = true;
    error = "";
    const fields = Object.fromEntries(["role", "age", "origin", "description"].map((k) => [k, card[k].trim()]).filter(([, v]) => v));
    try {
      const r = await post("/api/card-create", { name: card.name.trim(), category: card.category, fields });
      toast(`Karte „${r.fields.display_name}“ angelegt.`);
      await reloadLibrary();
      onclose();
      openOverlay({ karte: r.key });
    } catch (err) {
      error = err.message;
    }
    busy = false;
  }
  const close = () => !busy && onclose();
</script>

<Dialog label="Neue Karte" onclose={close}>
  <form class="flex flex-col gap-4" onsubmit={submit}>
    <h2 class="text-lg font-semibold tracking-tight">Neue Karte</h2>
    <Field label="Name" hint="Daraus wird auch der Ordnername, Leerzeichen werden zu Bindestrichen.">
      <Input required maxlength="100" placeholder="z. B. Jessy Fraser" bind:value={card.name} />
    </Field>
    <Field label="Kategorie">
      <Select required bind:value={card.category}>
        <option value="" disabled>Bitte wählen</option>
        {#each categories() as c}<option value={c}>{c}</option>{/each}
      </Select>
    </Field>
    <Field label="Rolle oder Funktion (optional)"><Input bind:value={card.role} /></Field>
    <Field label="Alter (optional)" hint={AGE_HELP}>
      <Input bind:value={card.age} />
      <span class="text-xs {mode === 'minor' ? 'text-warn' : 'text-muted'}">Modus: <strong>{ageModeLabel(mode)}</strong>{mode === "minor" ? " · Erwachsenen-Inhalt dauerhaft gesperrt" : ""}</span>
    </Field>
    <Field label="Herkunft" hint={mode === "minor" ? "Kinder-/Jugend-Karte: keine Fotos realer Kinder. „Erfundene Figur“ ausdrücklich wählen." : "Erwachsenen-Inhalt gibt es nur bei erfundenen Figuren ab 18, mit Fotos realer Personen nie."}>
      <Select bind:value={card.origin}>
        {#each ORIGIN_OPTIONS as [v, t]}<option value={v} disabled={mode === "minor" && v === "real_photo"}>{t}</option>{/each}
      </Select>
    </Field>
    <Field label="Beschreibung (optional)"><Textarea rows="3" maxlength="5000" bind:value={card.description} /></Field>
    <p class="text-[12.5px] text-muted">Bilder fügst du danach auf der Karte hinzu.</p>
    {#if error}<Note tone="bad">{error}</Note>{/if}
    <div class="flex justify-end gap-2">
      <Button disabled={busy} onclick={close}>Abbrechen</Button>
      <Button type="submit" variant="primary" disabled={busy || !card.name.trim() || !card.category}>Karte anlegen</Button>
    </div>
  </form>
</Dialog>
