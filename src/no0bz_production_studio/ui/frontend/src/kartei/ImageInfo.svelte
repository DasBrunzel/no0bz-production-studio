<script>
  // Erstellungsinfos eines Bildes: Anzeige und eigene Eintraege (.info.json).
  import { put } from "@lib/api.js";
  import { INFO_FIELDS, INFO_LONG } from "@lib/labels.js";
  import { fail, toast, unsaved } from "@lib/ui.svelte.js";
  import Button from "../ui/Button.svelte";
  import Facts from "../ui/Facts.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Section from "../ui/Section.svelte";
  import Textarea from "../ui/Textarea.svelte";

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

<Section title="Erstellung dieses Bildes">
  <Facts>
    {#each filled as [k, label]}
      <dt>{label}</dt><dd class={k === "seed" ? "font-mono text-[12.5px]" : ""}>{show(k)}</dd>
    {/each}
    {#if image.info.all_models}<dt>Alle Modelle</dt><dd class="font-mono text-[12.5px]">{image.info.all_models.join("\n")}</dd>{/if}
  </Facts>
  <details>
    <summary class="cursor-pointer py-1 hover:text-accent">Angaben zum Bild eintragen oder korrigieren</summary>
    <form class="mt-3 flex flex-col gap-4" onsubmit={save}>
      <p class="text-[12.5px] text-muted">Eigene Einträge ersetzen nur die Anzeige. Leere Felder zeigen den automatischen Wert.</p>
      <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
        {#each INFO_FIELDS as [k, label]}
          {#if INFO_LONG.includes(k)}
            <Field {label} class="col-span-full"><Textarea rows="3" placeholder={image.auto[k] != null ? "auto: " + String(image.auto[k]).slice(0, 80) : ""} bind:value={fields[k]} /></Field>
          {:else}
            <Field {label}><Input placeholder={image.auto[k] != null ? "auto: " + String(image.auto[k]).slice(0, 40) : ""} bind:value={fields[k]} /></Field>
          {/if}
        {/each}
      </div>
      <div><Button type="submit" variant="primary" disabled={saving}>Bildinfos speichern</Button></div>
    </form>
  </details>
</Section>
