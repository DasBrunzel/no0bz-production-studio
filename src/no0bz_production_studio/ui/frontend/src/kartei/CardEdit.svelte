<script>
  import { post, put } from "@lib/api.js";
  import { AGE_HELP, CARD_FIELDS, CARD_LONG, ORIGIN_OPTIONS, ageMode, ageModeLabel } from "@lib/labels.js";
  import { ask, fail, mayLeave, toast, unsaved } from "@lib/ui.svelte.js";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Select from "../ui/Select.svelte";
  import Textarea from "../ui/Textarea.svelte";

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

<form class="flex flex-col gap-4" onsubmit={save}>
  <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
    {#each CARD_FIELDS as [k, label]}
      {#if k === "category"}
        <Field {label} class="col-span-full">
          <Select bind:value={fields.category}>{#each card.categories as c}<option value={c}>{c}</option>{/each}</Select>
        </Field>
      {:else if CARD_LONG.includes(k)}
        <Field {label} class="col-span-full"><Textarea rows="3" maxlength="5000" bind:value={fields[k]} /></Field>
      {:else if k === "origin"}
        <Field {label} class="col-span-full" hint={mode === "minor"
          ? "Kinder-/Jugend-Karte: keine Fotos realer Kinder. Bitte „Erfundene Figur“ ausdrücklich wählen, sonst bleibt sie für Aufträge gesperrt."
          : "Bestimmt, ob Erwachsenen-Inhalt mit dieser Karte möglich ist: nur bei erfundenen Figuren ab 18. Mit Fotos realer Personen nie."}>
          <Select bind:value={fields.origin}>
            {#each ORIGIN_OPTIONS as [v, t]}<option value={v} disabled={mode === "minor" && v === "real_photo"}>{t}</option>{/each}
          </Select>
        </Field>
      {:else if k === "age"}
        <Field {label} class="col-span-full" hint={AGE_HELP}>
          <Input bind:value={fields.age} />
          <span class="text-xs {mode === 'minor' ? 'text-warn' : 'text-muted'}">Modus: <strong>{ageModeLabel(mode)}</strong>{mode === "minor" ? " · Erwachsenen-Inhalt dauerhaft gesperrt" : ""}</span>
        </Field>
      {:else}
        <Field {label}><Input bind:value={fields[k]} /></Field>
      {/if}
    {/each}
  </div>
  <div class="flex gap-2">
    <Button type="submit" variant="primary" disabled={saving}>Karte speichern</Button>
    <Button disabled={saving} onclick={async () => (await mayLeave(["card"])) && oncancel()}>Abbrechen</Button>
  </div>
</form>
