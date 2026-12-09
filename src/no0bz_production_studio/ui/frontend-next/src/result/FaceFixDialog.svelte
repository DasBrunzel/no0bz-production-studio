<script>
  import { api, cardImage, qs } from "@lib/api.js";
  import { startFix } from "@lib/facefix.svelte.js";
  import { similarity } from "@lib/labels.js";
  import { store } from "@lib/store.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Facts from "../ui/Facts.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Textarea from "../ui/Textarea.svelte";

  // result: Vergleichswerte zu genau diesem Gesicht und dieser Karte, falls vorhanden
  let { path, index, cardKey, title, result, onclose } = $props();
  let pictures = $state.raw(null);
  let ref = $state(""); // "" = automatisch
  let note = $state("");
  let seed = $state(null);
  let busy = $state(false);
  let error = $state("");

  const value = $derived(result?.similarity_max);
  const measured = $derived(new Map((result?.per_ref || []).map((r) => [r.file, r.similarity])));

  // svelte-ignore state_referenced_locally
  api("/api/card?" + qs({ key: cardKey })).then((d) => (pictures = d.images)).catch((e) => (error = e.message));

  async function submit(e) {
    e.preventDefault();
    if (busy) return;
    busy = true;
    error = "";
    try {
      await startFix({ path, index, key: cardKey, ref_file: ref || null, engine: "flux2_9b", seed: seed ?? null, note: note.trim() || null }, title);
      onclose();
    } catch (err) {
      error = err.status === 404 ? "Der laufende Studio-Server kennt diese Funktion noch nicht. Bitte das Studio neu starten." : err.message;
    }
    busy = false;
  }
  const close = () => !busy && onclose();
  const tile = "peer-checked:outline-2 peer-checked:outline-offset-1 peer-checked:outline-accent peer-checked:text-fg peer-focus-visible:outline-3 peer-focus-visible:outline-offset-1 peer-focus-visible:outline-fg";
</script>

<Dialog label="Gesicht korrigieren" onclose={close}>
  <form class="flex flex-col gap-4" onsubmit={submit}>
    <h2 class="text-lg font-semibold tracking-tight">Gesicht {index + 1} korrigieren</h2>
    <Facts>
      <dt>Charakter</dt><dd>{title}</dd>
      <dt>Ähnlichkeit jetzt</dt>
      <dd>{#if !result}noch nicht verglichen{:else if value == null}nicht messbar, kein Gesicht in den Kartenbildern{:else}<Mark {...similarity(value)} />{/if}</dd>
      <dt>Engine</dt><dd>Klein 9B</dd>
    </Facts>
    {#if value >= 0.45}
      <Note tone="warn">Dieses Gesicht passt schon recht gut. Hier bringt die Korrektur meist nichts und kann es sogar etwas verschlechtern.</Note>
    {:else}
      <Note>Hilft vor allem bei Gesichtern, die deutlich abweichen (Ähnlichkeit unter etwa 0,45).</Note>
    {/if}

    <fieldset class="m-0 min-w-0 border-0 p-0">
      <legend class="mb-1.5 p-0 text-[13px] text-muted">Referenzbild</legend>
      <div class="grid max-h-64 grid-cols-[repeat(auto-fill,minmax(96px,1fr))] gap-2 overflow-y-auto p-1">
        <label class="relative cursor-pointer">
          <input class="peer absolute inset-0 size-full cursor-pointer opacity-0" type="radio" name="ref" value="" bind:group={ref} />
          <span class="flex min-h-24 flex-col items-center justify-center gap-1 rounded-xl border border-dashed border-line-strong p-1.5 text-center text-[11.5px] text-muted peer-checked:border-accent {tile}"><b class="text-[12.5px] font-medium text-fg">Automatisch</b>bestes passendes Bild</span>
        </label>
        {#each pictures || [] as p (p.name)}
          <label class="relative cursor-pointer" title={p.name}>
            <input class="peer absolute inset-0 size-full cursor-pointer opacity-0" type="radio" name="ref" value={p.name} aria-label={p.info.title || p.name} bind:group={ref} />
            <span class="flex h-full flex-col gap-1 rounded-xl text-center text-[11.5px] text-muted {tile}">
              <img class="aspect-square w-full rounded-xl bg-mat object-cover object-[50%_20%]" loading="lazy" src={cardImage(cardKey, p.name)} alt="" />
              {#if measured.has(p.name)}{similarity(measured.get(p.name)).label}{:else if result}kein Gesicht{:else}&nbsp;{/if}
            </span>
          </label>
        {/each}
      </div>
    </fieldset>
    {#if ref && !measured.has(ref)}
      <Note tone="warn">{result ? "In diesem Bild wurde beim letzten Vergleich kein Gesicht erkannt." : "Ob in diesem Bild ein Gesicht erkennbar ist, wurde noch nicht geprüft."} Ohne erkennbares Gesicht nimmt das Studio automatisch ein anderes Bild. Welches verwendet wurde, steht beim Ergebnis.</Note>
    {/if}

    <Field label="Zusatzanweisung (optional, am besten Englisch)" hint="Nenne keine Merkmale wie Bart oder Brille, außer du willst sie im Bild haben.">
      <Textarea rows="2" maxlength="300" bind:value={note} />
    </Field>
    <Field label="Seed (leer = zufällig)" class="max-w-56"><Input class="font-mono" type="number" min="0" step="1" bind:value={seed} /></Field>

    <Note>Es entsteht ein <b>neues</b> Bild, das Original bleibt. Das neue Bild ist ungeprüft, die Freigabe machst du.</Note>
    {#if !store.info.comfy.ok}<Note tone="warn">ComfyUI ist nicht erreichbar. Der Auftrag würde fehlschlagen.</Note>{/if}
    {#if error}<Note tone="bad">{error}</Note>{/if}
    <div class="flex justify-end gap-2">
      <Button disabled={busy} onclick={close}>Abbrechen</Button>
      <Button type="submit" variant="primary" disabled={busy || !pictures}><Icon name="face" size={16} />{busy ? "Wird gestartet …" : "Gesicht korrigieren"}</Button>
    </div>
  </form>
</Dialog>
