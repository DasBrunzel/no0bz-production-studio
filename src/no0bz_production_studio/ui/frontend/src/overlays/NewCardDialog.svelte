<script>
  import { MIN_AGE, isAgeError } from "../lib/labels.js";
  import { post } from "../lib/api.js";
  import { openOverlay } from "../lib/router.svelte.js";
  import { categories, reloadLibrary } from "../lib/store.svelte.js";
  import { toast } from "../lib/ui.svelte.js";
  import Dialog from "../components/Dialog.svelte";
  import Note from "../components/Note.svelte";

  let { category = "", onclose } = $props();
  // svelte-ignore state_referenced_locally
  let card = $state({ name: "", category: categories().includes(category) ? category : "", role: "", age: "", description: "" });
  let busy = $state(false);
  let error = $state("");

  async function submit(e) {
    e.preventDefault();
    busy = true;
    error = "";
    const fields = Object.fromEntries(["role", "age", "description"].map((k) => [k, card[k].trim()]).filter(([, v]) => v));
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
      <input class="input" aria-invalid={isAgeError(error)} bind:value={card.age} oninput={() => isAgeError(error) && (error = "")} />
      <small class={isAgeError(error) ? "t-bad" : "muted"}>{isAgeError(error) ? error : MIN_AGE}</small>
    </label>
    <label class="field"><span>Beschreibung (optional)</span><textarea rows="3" maxlength="5000" bind:value={card.description}></textarea></label>
    <p class="muted small">Bilder fügst du danach auf der Karte hinzu.</p>
    {#if error && !isAgeError(error)}<Note tone="bad">{error}</Note>{/if}
    <div class="row buttons">
      <button type="button" class="btn" disabled={busy} onclick={close}>Abbrechen</button>
      <button class="btn primary" disabled={busy || !card.name.trim() || !card.category}>Karte anlegen</button>
    </div>
  </form>
</Dialog>

<style>
  .buttons { justify-content: flex-end; }
</style>
