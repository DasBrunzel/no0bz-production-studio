<script>
  import { AGE_HELP, ORIGIN_OPTIONS, ageMode, ageModeLabel } from "../lib/labels.js";
  import { post } from "../lib/api.js";
  import { openOverlay } from "../lib/router.svelte.js";
  import { categories, reloadLibrary } from "../lib/store.svelte.js";
  import { toast } from "../lib/ui.svelte.js";
  import Dialog from "../components/Dialog.svelte";
  import Note from "../components/Note.svelte";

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
  <form class="stack" onsubmit={submit}>
    <h2>Neue Karte</h2>
    <label class="field"><span>Name</span>
      <input class="input" required maxlength="100" placeholder="z. B. Jessy Fraser" bind:value={card.name} />
      <small class="muted">Daraus wird auch der Ordnername, Leerzeichen werden zu Bindestrichen.</small>
    </label>
    <label class="field"><span>Kategorie</span>
      <select required bind:value={card.category}>
        <option value="" disabled>Bitte wählen</option>
        {#each categories() as c}<option value={c}>{c}</option>{/each}
      </select>
    </label>
    <label class="field"><span>Rolle oder Funktion (optional)</span><input class="input" bind:value={card.role} /></label>
    <label class="field"><span>Alter (optional)</span>
      <input class="input" bind:value={card.age} />
      <small class="muted">{AGE_HELP}</small>
      <small class={mode === "minor" ? "t-warn" : "muted"}>Modus: <strong>{ageModeLabel(mode)}</strong>{mode === "minor" ? " · Erwachsenen-Inhalt dauerhaft gesperrt" : ""}</small>
    </label>
    <label class="field"><span>Herkunft</span>
      <select bind:value={card.origin}>
        {#each ORIGIN_OPTIONS as [v, t]}<option value={v} disabled={mode === "minor" && v === "real_photo"}>{t}</option>{/each}
      </select>
      <small class="muted">{mode === "minor" ? "Kinder-/Jugend-Karte: keine Fotos realer Kinder. „Erfundene Figur“ ausdrücklich wählen." : "Erwachsenen-Inhalt gibt es nur bei erfundenen Figuren ab 18, mit Fotos realer Personen nie."}</small>
    </label>
    <label class="field"><span>Beschreibung (optional)</span><textarea rows="3" maxlength="5000" bind:value={card.description}></textarea></label>
    <p class="muted small">Bilder fügst du danach auf der Karte hinzu.</p>
    {#if error}<Note tone="bad">{error}</Note>{/if}
    <div class="row buttons">
      <button type="button" class="btn" disabled={busy} onclick={close}>Abbrechen</button>
      <button class="btn primary" disabled={busy || !card.name.trim() || !card.category}>Karte anlegen</button>
    </div>
  </form>
</Dialog>

<style>
  .buttons { justify-content: flex-end; }
</style>
