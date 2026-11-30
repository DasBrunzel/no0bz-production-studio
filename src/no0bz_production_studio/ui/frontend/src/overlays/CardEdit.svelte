<script>
  import { post, put } from "../lib/api.js";
  import { AGE_HELP, CARD_FIELDS, CARD_LONG, ORIGIN_OPTIONS, ageMode, ageModeLabel } from "../lib/labels.js";
  import { ask, fail, mayLeave, toast, unsaved } from "../lib/ui.svelte.js";

  let { card, onsaved, oncancel } = $props();
  // svelte-ignore state_referenced_locally
  const start = Object.fromEntries(CARD_FIELDS.map(([k]) => [k, card.fields[k] || ""]));
  let fields = $state({ ...start });
  let saving = $state(false);
  const mode = $derived(ageMode(fields.age));
  // Kinder-/Jugend-Karte: nur "Erfundene Figur" ist moeglich (keine Fotos realer Kinder); gesetzt werden muss es ausdruecklich.
  $effect(() => { if (mode === "minor" && fields.origin === "real_photo") fields.origin = ""; });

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
      fail(err);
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
        {:else if k === "origin"}
          <select bind:value={fields.origin} aria-describedby="origin-help">
            {#each ORIGIN_OPTIONS as [v, t]}<option value={v} disabled={mode === "minor" && v === "real_photo"}>{t}</option>{/each}
          </select>
          <small id="origin-help" class="muted">
            {#if mode === "minor"}Kinder-/Jugend-Karte: keine Fotos realer Kinder. Bitte „Erfundene Figur“ ausdrücklich wählen, sonst bleibt sie für Aufträge gesperrt.
            {:else}Bestimmt, ob Erwachsenen-Inhalt mit dieser Karte möglich ist: nur bei erfundenen Figuren ab 18. Mit Fotos realer Personen nie.{/if}
          </small>
        {:else}
          <input class="input" aria-describedby={k === "age" ? "age-help" : undefined} bind:value={fields[k]} />
          {#if k === "age"}
            <small id="age-help" class="muted">{AGE_HELP}</small>
            <small class={mode === "minor" ? "t-warn" : "muted"}>Modus: <strong>{ageModeLabel(mode)}</strong>{mode === "minor" ? " · Erwachsenen-Inhalt dauerhaft gesperrt" : ""}</small>
          {/if}
        {/if}
      </label>
    {/each}
  </div>
  <div class="row">
    <button class="btn primary" disabled={saving}>Karte speichern</button>
    <button type="button" class="btn" disabled={saving} onclick={async () => (await mayLeave(["card"])) && oncancel()}>Abbrechen</button>
  </div>
</form>
