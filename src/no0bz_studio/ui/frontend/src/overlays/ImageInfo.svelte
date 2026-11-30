<script>
  // Erstellungsinfos eines Bildes: Anzeige und eigene Eintraege (.info.json).
  import { put } from "../lib/api.js";
  import { INFO_FIELDS, INFO_LONG } from "../lib/labels.js";
  import { fail, toast, unsaved } from "../lib/ui.svelte.js";

  let { cardKey, image, onsaved } = $props();
  // Die Komponente wird je Bild und Datenstand neu erzeugt, deshalb reicht der Startwert.
  // svelte-ignore state_referenced_locally
  const start = Object.fromEntries(INFO_FIELDS.map(([k]) => [k, String(image.manual[k] ?? "")]));
  let fields = $state({ ...start });
  let saving = $state(false);

  $effect(() => {
    unsaved.info = INFO_FIELDS.some(([k]) => fields[k] !== start[k]);
    return () => (unsaved.info = false);
  });

  async function save(e) {
    e.preventDefault();
    saving = true;
    try {
      const d = await put("/api/card-image-info", { key: cardKey, filename: image.name, fields: { ...fields } });
      toast("Bildinfos gespeichert.");
      onsaved(d);
    } catch (err) {
      fail(err);
    }
    saving = false;
  }
  const filled = $derived(INFO_FIELDS.filter(([k]) => image.info[k] != null && image.info[k] !== ""));
  function show(k) {
    const v = String(image.info[k]);
    return k === "created" && /^\d{4}-\d\d-\d\dT/.test(v) ? new Date(v).toLocaleString("de-DE", { dateStyle: "medium", timeStyle: "short" }) : v;
  }
</script>

<section>
  <h2>Erstellung dieses Bildes</h2>
  <dl class="facts">
    {#each filled as [k, label]}
      <dt>{label}</dt><dd class:mono={k === "seed"}>{show(k)}</dd>
    {/each}
    {#if image.info.all_models}<dt>Alle Modelle</dt><dd class="mono">{image.info.all_models.join("\n")}</dd>{/if}
  </dl>
  <details>
    <summary>Angaben zum Bild eintragen oder korrigieren</summary>
    <form class="stack" onsubmit={save}>
      <p class="muted small">Eigene Einträge ersetzen nur die Anzeige. Leere Felder zeigen den automatischen Wert.</p>
      <div class="form-grid">
        {#each INFO_FIELDS as [k, label]}
          <label class="field" class:wide={INFO_LONG.includes(k)}>
            <span>{label}</span>
            {#if INFO_LONG.includes(k)}
              <textarea rows="3" placeholder={image.auto[k] != null ? "auto: " + String(image.auto[k]).slice(0, 80) : ""} bind:value={fields[k]}></textarea>
            {:else}
              <input class="input" placeholder={image.auto[k] != null ? "auto: " + String(image.auto[k]).slice(0, 40) : ""} bind:value={fields[k]} />
            {/if}
          </label>
        {/each}
      </div>
      <div><button class="btn primary" disabled={saving}>Bildinfos speichern</button></div>
    </form>
  </details>
</section>
