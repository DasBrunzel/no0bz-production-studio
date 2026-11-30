<script>
  import { api, cardImage, qs } from "../lib/api.js";
  import { startFix } from "../lib/facefix.svelte.js";
  import { similarity } from "../lib/labels.js";
  import { store } from "../lib/store.svelte.js";
  import Dialog from "../components/Dialog.svelte";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";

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
</script>

<Dialog label="Gesicht korrigieren" onclose={close}>
  <form class="stack" onsubmit={submit}>
    <h2>Gesicht {index + 1} korrigieren</h2>
    <dl class="facts">
      <dt>Charakter</dt><dd>{title}</dd>
      <dt>Ähnlichkeit jetzt</dt>
      <dd>{#if !result}noch nicht verglichen{:else if value == null}nicht messbar, kein Gesicht in den Kartenbildern{:else}<Mark {...similarity(value)} />{/if}</dd>
      <dt>Engine</dt><dd>Klein 9B</dd>
    </dl>
    {#if value >= 0.45}
      <Note tone="warn">Dieses Gesicht passt schon recht gut. Hier bringt die Korrektur meist nichts und kann es sogar etwas verschlechtern.</Note>
    {:else}
      <Note>Hilft vor allem bei Gesichtern, die deutlich abweichen (Ähnlichkeit unter etwa 0,45).</Note>
    {/if}

    <fieldset class="refs">
      <legend>Referenzbild</legend>
      <div class="grid">
        <label class="auto"><input type="radio" name="ref" value="" bind:group={ref} /><span><b>Automatisch</b>bestes passendes Bild</span></label>
        {#each pictures || [] as p (p.name)}
          <label title={p.name}>
            <input type="radio" name="ref" value={p.name} aria-label={p.info.title || p.name} bind:group={ref} />
            <span><img loading="lazy" src={cardImage(cardKey, p.name)} alt="" />
              {#if measured.has(p.name)}{similarity(measured.get(p.name)).label}{:else if result}kein Gesicht{:else}&nbsp;{/if}
            </span>
          </label>
        {/each}
      </div>
    </fieldset>
    {#if ref && !measured.has(ref)}
      <Note tone="warn">{result ? "In diesem Bild wurde beim letzten Vergleich kein Gesicht erkannt." : "Ob in diesem Bild ein Gesicht erkennbar ist, wurde noch nicht geprüft."} Ohne erkennbares Gesicht nimmt das Studio automatisch ein anderes Bild. Welches verwendet wurde, steht beim Ergebnis.</Note>
    {/if}

    <label class="field"><span>Zusatzanweisung (optional, am besten Englisch)</span>
      <textarea rows="2" maxlength="300" bind:value={note}></textarea>
      <small class="muted">Nenne keine Merkmale wie Bart oder Brille, außer du willst sie im Bild haben.</small>
    </label>
    <label class="field seed"><span>Seed (leer = zufällig)</span><input class="input mono" type="number" min="0" step="1" bind:value={seed} /></label>

    <Note>Es entsteht ein <b>neues</b> Bild, das Original bleibt. Das neue Bild ist ungeprüft, die Freigabe machst du.</Note>
    {#if !store.info.comfy.ok}<Note tone="warn">ComfyUI ist nicht erreichbar. Der Auftrag würde fehlschlagen.</Note>{/if}
    {#if error}<Note tone="bad">{error}</Note>{/if}
    <div class="row buttons">
      <button type="button" class="btn" disabled={busy} onclick={close}>Abbrechen</button>
      <button class="btn primary" disabled={busy || !pictures}><Icon name="face" size={16} />{busy ? "Wird gestartet …" : "Gesicht korrigieren"}</button>
    </div>
  </form>
</Dialog>

<style>
  .refs legend { margin-bottom: 6px; padding: 0; font-size: 12.5px; color: var(--muted); }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(96px, 1fr)); gap: 8px; max-height: 260px; padding: 3px; overflow-y: auto; }
  .grid label { position: relative; cursor: pointer; }
  .grid input { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer; }
  .grid span { display: flex; flex-direction: column; gap: 4px; height: 100%; font-size: 11.5px; color: var(--muted); text-align: center; }
  .grid img { width: 100%; aspect-ratio: 1; object-fit: cover; object-position: 50% 20%; border-radius: var(--r-img); background: var(--mat); }
  .auto span { align-items: center; justify-content: center; min-height: 96px; padding: 6px; border: 1px dashed var(--field); border-radius: var(--r-img); }
  .auto b { color: var(--text); font-size: 12.5px; }
  .grid input:checked + span { outline: 2px solid var(--select); outline-offset: 1px; border-radius: var(--r-img); color: var(--text); }
  .grid label:has(:focus-visible) span { outline: 3px solid var(--text); outline-offset: 1px; }
  .seed { max-width: 220px; }
  .buttons { justify-content: flex-end; }
</style>
