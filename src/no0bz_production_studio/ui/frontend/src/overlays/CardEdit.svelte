<script>
  import { post, put } from "../lib/api.js";
  import { CARD_FIELDS, CARD_LONG, MIN_AGE, isAgeError } from "../lib/labels.js";
  import { ask, fail, mayLeave, toast, unsaved } from "../lib/ui.svelte.js";

  let { card, onsaved, oncancel } = $props();
  // svelte-ignore state_referenced_locally
  const start = Object.fromEntries(CARD_FIELDS.map(([k]) => [k, card.fields[k] || ""]));
  let fields = $state({ ...start });
  let saving = $state(false);
  let ageError = $state("");

  $effect(() => {
    unsaved.card = CARD_FIELDS.some(([k]) => fields[k] !== start[k]);
    return () => (unsaved.card = false);
  });

  async function save(e) {
    e.preventDefault();
    const { category, ...rest } = fields;
    const moves = category !== card.fields.category;
    if (moves && !(await ask({
      title: `Ordner nach „${category}“ verschieben?`,
      text: `Der ganze Ordner „${card.folder}“ mit allen Bildern, Begleitdateien und der Karte wird verschoben.`,
      confirm: "Speichern und verschieben",
    }))) return;
    saving = true;
    ageError = "";
    try {
      // Erst speichern, dann verschieben: card.json wandert mit, und bei einem Konflikt ist nichts verloren.
      const d = await put("/api/card", { key: card.key, fields: rest });
      Object.assign(start, rest);
      let key = card.key;
      if (moves) {
        try {
          key = (await post("/api/card-category", { key, category })).key;
        } catch (err) {
          fail(new Error("Karte gespeichert, aber nicht verschoben: " + err.message));
          saving = false;
          onsaved(d, card.key);
          return;
        }
      }
      toast(moves ? `Karte gespeichert, Ordner nach „${category}“ verschoben.` : "Karte gespeichert.");
      unsaved.card = false;
      onsaved(d, key);
    } catch (err) {
      if (isAgeError(err.message)) ageError = err.message;
      else fail(err);
    }
    saving = false;
  }
</script>

<form class="stack" onsubmit={save}>
  <div class="form-grid">
    {#each CARD_FIELDS as [k, label]}
      <label class="field" class:wide={CARD_LONG.includes(k) || k === "category"}>
        <span>{label}</span>
        {#if k === "category"}
          <select bind:value={fields.category}>{#each card.categories as c}<option value={c}>{c}</option>{/each}</select>
        {:else if CARD_LONG.includes(k)}
          <textarea rows="3" maxlength="5000" bind:value={fields[k]}></textarea>
        {:else}
          <input class="input" aria-invalid={k === "age" && !!ageError} aria-describedby={k === "age" ? "age-help" : undefined} bind:value={fields[k]} oninput={() => k === "age" && (ageError = "")} />
          {#if k === "age"}<small id="age-help" class={ageError ? "t-bad" : "muted"}>{ageError || MIN_AGE}</small>{/if}
        {/if}
      </label>
    {/each}
  </div>
  <div class="row">
    <button class="btn primary" disabled={saving}>Karte speichern</button>
    <button type="button" class="btn" disabled={saving} onclick={async () => (await mayLeave(["card"])) && oncancel()}>Abbrechen</button>
  </div>
</form>
