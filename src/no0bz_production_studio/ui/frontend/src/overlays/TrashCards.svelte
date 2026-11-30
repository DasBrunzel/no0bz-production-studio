<script>
  // Ganze Karten in den Papierkorb. Ab vier Karten zusaetzlich mit eingetipptem Text.
  import { api, post, qs } from "../lib/api.js";
  import { images } from "../lib/labels.js";
  import { form, loadCards, loadRefs, reloadLibrary, store } from "../lib/store.svelte.js";
  import { jobsOpen } from "../lib/trash.js";
  import { toast } from "../lib/ui.svelte.js";
  import Dialog from "../components/Dialog.svelte";
  import Note from "../components/Note.svelte";
  import TypedConfirm from "../components/TypedConfirm.svelte";

  let { keys, ondone, onclose } = $props();
  let items = $state.raw(null);
  let error = $state("");

  /** Aktuelle Angaben je Karte. Der Ordner wandert komplett mit, also zaehlen auch Bilder in Unterordnern. */
  async function read(list) {
    await Promise.all([loadCards(), loadRefs()]);
    return Promise.all(list.map(async (key) => {
      const card = await api("/api/card?" + qs({ key }));
      const listed = store.cards.find((c) => c.key === key);
      const inside = store.refs.filter((r) => r.id.startsWith(key + "/"));
      return {
        key,
        title: card.fields.display_name,
        folder: card.folder,
        category: card.fields.category,
        total: inside.length,
        nested: inside.filter((r) => r.id.split("/").length > 3).length,
        scene: form.refs.filter((r) => r.id.startsWith(key + "/")).length,
        // Ordner mit Bildern, die /api/cards auslaesst, sind Modellordner ohne Gruppe.
        model: listed ? !!listed.is_model_folder : card.images.length > 0,
      };
    }));
  }
  // svelte-ignore state_referenced_locally
  read(keys).then((r) => (items = r)).catch((e) => (error = e.message));

  const n = $derived(items?.length ?? 0);
  const total = $derived(items?.reduce((sum, c) => sum + c.total, 0) ?? 0);
  const scene = $derived(items?.reduce((sum, c) => sum + c.scene, 0) ?? 0);
  const phrase = $derived(n > 3 ? `${n} KARTEN LOESCHEN` : "");

  async function check() {
    let now;
    try {
      now = await read(items.map((c) => c.key));
    } catch (e) {
      if (e.status !== 400) throw e;
      return "Mindestens eine Karte gibt es unter diesem Namen nicht mehr. Es wurde nichts verschoben. Schließe das Fenster und wähle die Karten neu aus.";
    }
    if (JSON.stringify(now) === JSON.stringify(items)) return "";
    items = now;
    return "Inzwischen hat sich etwas geändert. Es wurde nichts verschoben. Bitte prüfe die neuen Angaben.";
  }

  async function action() {
    const failed = [];
    let files = 0;
    for (const c of items) {
      try {
        files += (await post("/api/card-trash", { key: c.key })).trashed_files;
      } catch (e) {
        failed.push({ card: c, text: `${c.title}: ${e.message}` });
      }
    }
    const done = items.length - failed.length;
    await reloadLibrary();
    if (done) toast(`${done === 1 ? "1 Karte" : `${done} Karten`} in den Papierkorb verschoben (${files} ${files === 1 ? "Datei" : "Dateien"}).`);
    if (failed.length) {
      items = failed.map((f) => f.card);
      throw new Error("Nicht verschoben: " + failed.map((f) => f.text).join(" "));
    }
  }
</script>

{#if items}
  <TypedConfirm title={n === 1 ? `Karte „${items[0].title}“ löschen?` : `${n} Karten löschen?`} {phrase}
    confirm="In den Papierkorb" {check} {action} {ondone} {onclose}>
    <dl class="cards">
      {#each items as c (c.key)}
        <dt><b>{c.title}</b><span class="muted small">{c.category}, Ordner <span class="mono">{c.folder}</span></span>
          {#if c.model}<span class="t-warn small">Modellordner: Er enthält Bilder verschiedener Motive.</span>{/if}
        </dt>
        <dd>{images(c.total)}{#if c.nested}<br /><span class="muted small">davon {c.nested} in Unterordnern</span>{/if}</dd>
      {/each}
    </dl>
    {#if n > 1}<p>Zusammen {images(total)}.</p>{/if}
    {#if scene}<Note tone="warn">{images(scene)} davon {scene === 1 ? "gehört" : "gehören"} zur aktuellen Szene.</Note>{/if}
    {#if jobsOpen()}<Note tone="warn">Laufende oder wartende Aufträge mit diesen Bildern können danach fehlschlagen.</Note>{/if}
    <Note>{n === 1 ? "Der Ordner wird" : "Die Ordner werden"} mit allen Bildern und Angaben in _papierkorb verschoben, nicht endgültig gelöscht. Das gilt auch für Unterordner und andere Dateien darin.</Note>
  </TypedConfirm>
{:else}
  <Dialog label="Karten löschen" {onclose}>
    <div class="stack">
      {#if error}<Note tone="bad">{error}</Note>{:else}<p class="muted">Angaben werden geladen …</p>{/if}
      <div><button type="button" class="btn" onclick={onclose}>Schließen</button></div>
    </div>
  </Dialog>
{/if}

<style>
  .cards { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 12px 16px; }
  .cards dt { display: flex; flex-direction: column; overflow-wrap: anywhere; }
  .cards dd { text-align: right; font-variant-numeric: tabular-nums; }
</style>
