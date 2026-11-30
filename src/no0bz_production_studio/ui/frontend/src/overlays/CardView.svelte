<script>
  import { tick } from "svelte";
  import { api, cardImage, post, put, qs } from "../lib/api.js";
  import { CARD_FIELDS, originLabel } from "../lib/labels.js";
  import { viewerKeys } from "../lib/keys.js";
  import { closeOverlay, swapOverlay } from "../lib/router.svelte.js";
  import { remember } from "../lib/targets.js";
  import { store, addRef, form, reloadLibrary } from "../lib/store.svelte.js";
  import { ask, fail, mayLeave, toast } from "../lib/ui.svelte.js";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import Stage from "../components/Stage.svelte";
  import Viewer from "../components/Viewer.svelte";
  import CardEdit from "./CardEdit.svelte";
  import TrashCards from "./TrashCards.svelte";
  import UploadDialog from "./UploadDialog.svelte";
  import ImageInfo from "./ImageInfo.svelte";

  // Wird je Karte neu erzeugt ({#key}); das gezeigte Bild steht in der Adresse.
  let { key, image } = $props();
  let d = $state.raw(null);
  let error = $state("");
  let editing = $state(false);
  let busy = $state(false);
  let uploading = $state(false);
  let deleting = $state(false);
  let zoomed = $state(false);
  let target = $state("");
  let newFolder = $state("");
  let stripEl = $state();

  const img = $derived(d && (d.images.find((i) => i.name === image) || d.images.find((i) => i.name === d.fields.main_image) || d.images[0]));
  const filled = $derived(d ? CARD_FIELDS.slice(1).filter(([k]) => d.fields[k]) : []);
  const index = $derived(img ? d.images.indexOf(img) : -1);
  const isMain = $derived(img && img.name === d.fields.main_image);
  const ref = $derived(img && store.refs.find((r) => r.id === `${key}/${img.name}`));
  const root = $derived(key.slice(0, key.indexOf("/")));
  const folders = $derived([...new Set(store.cards.filter((c) => c.key.split("/")[0] === root && c.folder !== d?.folder).map((c) => c.folder))]);

  async function load() {
    try {
      const r = await api("/api/card?" + qs({ key }));
      error = "";
      d = r;
    } catch (e) {
      error = e.message;
    }
  }
  load();
  if (!store.cardsLoaded) reloadLibrary();

  $effect(() => {
    if (img) tick().then(() => stripEl?.querySelector("[aria-current]")?.scrollIntoView({ block: "nearest", inline: "nearest" }));
  });

  /** Adresse der Karte; ohne Bild bleibt „bild“ weg. */
  const params = (karte, bild) => (bild ? { karte, bild } : { karte });

  async function generateFor() {
    if (!(await mayLeave())) return;
    form.project = d.fields.display_name;
    remember(form.project, key); // fuer „Als Referenz ablegen“
    toast(`Projekt „${form.project}“ ist eingestellt.`);
    location.hash = "#/erzeugen";
  }
  async function uploaded() {
    uploading = false;
    await load();
  }

  const show = (name) => swapOverlay({ karte: key, bild: name }, ["info"]);
  const step = (by) => d?.images[index + by] && show(d.images[index + by].name);

  /** Aktion ausfuehren, Bibliothek neu laden, danach `after` mit dem Ergebnis. */
  async function run(action, message, after) {
    busy = true;
    try {
      const r = await action();
      toast(message);
      await after(r);
      await reloadLibrary();
    } catch (e) {
      fail(e);
    }
    busy = false;
  }
  /** Das gezeigte Bild liegt nicht mehr in diesem Ordner. */
  async function afterRemoval() {
    if (d.images.length === 1) return closeOverlay();
    const neighbour = d.images[index + 1] || d.images[index - 1];
    await load();
    await swapOverlay({ karte: key, bild: neighbour.name }, []);
  }

  function saved(data, newKey) {
    editing = false;
    if (newKey !== key) swapOverlay(params(newKey, img?.name), []);
    else d = data;
    reloadLibrary();
  }

  const setMain = () => run(() => put("/api/card", { key, fields: { main_image: img.name } }), "Hauptbild gesetzt.", (r) => (d = r));

  async function changeCategory(e) {
    const select = e.currentTarget;
    const category = select.value;
    select.value = d.fields.category; // gilt erst nach der Bestaetigung
    if (!(await mayLeave())) return;
    const name = img.name;
    if (!(await ask({
      title: `Bild nach „${category}“ verschieben?`,
      text: `„${name}“ wird samt Begleitdateien in den Ordner dieser Kategorie gelegt.`,
      confirm: "Verschieben",
    }))) return;
    await run(() => post("/api/card-image-category", { key, filename: name, category }), `Nach „${category}“ verschoben.`,
      (r) => swapOverlay({ karte: r.moved_to, bild: r.file }, []));
  }

  async function renameImage() {
    if (!(await mayLeave(["info"]))) return;
    const old = img.name;
    const before = new Set(d.images.map((i) => i.name));
    const new_name = await ask({
      title: "Datei umbenennen", confirm: "Umbenennen",
      input: { label: "Neuer Dateiname (ohne Endung)", value: old.replace(/\.[^.]+$/, "") },
    });
    if (!new_name) return;
    await run(() => post("/api/card-image-rename", { key, filename: old, new_name }), "Datei umbenannt.", (r) => {
      const now = r.images.find((i) => !before.has(i.name));
      d = r;
      return swapOverlay({ karte: key, bild: now?.name ?? r.images[0].name }, []);
    });
  }

  async function moveImage(e) {
    e.preventDefault();
    const to = newFolder.trim() || target;
    if (!to || !(await mayLeave(["info"]))) return;
    const name = img.name;
    if (!(await ask({ title: `Bild nach „${to}“ verschieben?`, text: `„${name}“ wird samt Begleitdateien verschoben.`, confirm: "Verschieben" }))) return;
    await run(() => post("/api/card-image-move", { key, filename: name, target_folder: to }), `Nach „${to}“ verschoben.`, () => {
      target = newFolder = "";
      return afterRemoval();
    });
  }

  async function trashImage() {
    if (!(await mayLeave(["info"]))) return;
    const name = img.name;
    if (!(await ask({
      title: "Bild in den Papierkorb legen?",
      text: `„${name}“ wird in den Ordner _papierkorb verschoben und nicht endgültig gelöscht. Zurückholen kannst du es im Dateimanager.`,
      confirm: "In den Papierkorb", danger: true,
    }))) return;
    await run(() => post("/api/card-image-trash", { key, filename: name }), "In den Papierkorb gelegt.", afterRemoval);
  }

  async function renameFolder() {
    if (!(await mayLeave())) return;
    const new_name = await ask({
      title: "Ordner umbenennen", confirm: "Umbenennen",
      input: { label: "Neuer Ordnername", value: d.folder.replaceAll("-", " "), hint: "Aus Leerzeichen werden Bindestriche." },
    });
    if (!new_name) return;
    const name = img?.name;
    await run(() => post("/api/card-rename", { key, new_name }), "Ordner umbenannt.", (r) => swapOverlay(params(r.key, name), []));
  }

  function keys(e) {
    viewerKeys(e, { zoomed, prev: () => step(-1), next: () => step(1), toggleZoom: () => (zoomed = !zoomed) });
  }
</script>

{#snippet strip()}
  {#if d.images.length > 1}
    <div class="strip" bind:this={stripEl}>
      {#each d.images as i (i.name)}
        <button type="button" aria-label={i.info.title || i.name} title={i.name} aria-current={i === img ? "true" : undefined} onclick={() => show(i.name)}>
          <img loading="lazy" src={cardImage(key, i.name)} alt="" />
        </button>
      {/each}
    </div>
  {/if}
{/snippet}

{#snippet stage()}
  {#if img}
    <Stage src={cardImage(key, img.name, true)} alt={img.info.title || img.name} bind:zoomed {strip}
      onprev={index > 0 ? () => step(-1) : null} onnext={index < d.images.length - 1 ? () => step(1) : null}
      position="{index + 1} von {d.images.length}" />
  {:else}
    <div class="blank">{#if d}<Icon name="card" size={40} /><span>Noch kein Bild</span>{/if}</div>
  {/if}
{/snippet}

<Viewer label="Karte" title={d?.fields.display_name || key.split("/")[1]} onclose={closeOverlay} onkeydown={keys} {stage}>
  {#if error}
    <Note tone="bad">{error}</Note>
  {:else if !d}
    <p class="muted">Wird geladen …</p>
  {:else}
    <section>
      {#if editing}
        <CardEdit card={d} onsaved={saved} oncancel={() => (editing = false)} />
      {:else}
        <dl class="facts">
          {#if originLabel(d.fields.origin_effective)}<dt>Herkunft</dt><dd>{d.fields.origin_effective === "fictional" ? "Erfundene Figur" : d.fields.origin ? "Foto einer realen Person" : "Keine Angabe, gilt als Foto einer realen Person"}</dd>{/if}
          {#each filled as [k, label]}<dt>{label.replace(/ \(.*/, "")}</dt><dd>{d.fields[k]}</dd>{/each}
        </dl>
        {#if filled.length < 2}<p class="muted">Noch keine Angaben zu Aussehen, Outfit oder Rolle.</p>{/if}
        <div><button type="button" class="btn" onclick={() => (editing = true)}>Karte bearbeiten</button></div>
      {/if}
    </section>

    <section>
      <h2>Bilder hinzufügen</h2>
      <div class="row">
        <button type="button" class="btn" class:primary={!img} onclick={() => (uploading = true)}><Icon name="upload" size={16} />Bilder hochladen</button>
        <button type="button" class="btn" onclick={generateFor}><Icon name="create" size={16} />Bild für diese Karte erzeugen</button>
      </div>
      <p class="muted small">Beim Erzeugen wird der Kartenname als Projekt eingestellt. Legst du ein Ergebnis später als Referenz ab, sind Name und Kategorie dieser Karte schon eingetragen.</p>
    </section>

    {#if img}
    <section>
      <div class="file">
        <span class="mono">{img.name}</span>
        {#if isMain}<Mark icon="check" tone="ok" label="Hauptbild" />{/if}
      </div>
      <div class="row">
        {#if ref}<button type="button" class="btn" onclick={() => addRef(ref)}><Icon name="plus" size={16} />Zur Szene</button>{/if}
        {#if !isMain}<button type="button" class="btn" disabled={busy} onclick={setMain}>Als Hauptbild</button>{/if}
      </div>
      <label class="field">
        <span>Kategorie dieses Bildes (verschiebt das Bild)</span>
        <select value={d.fields.category} disabled={busy} onchange={changeCategory}>
          {#each d.categories as c}<option value={c}>{c}</option>{/each}
        </select>
      </label>
    </section>

    {#key img}<ImageInfo cardKey={key} image={img} onsaved={(data) => { d = data; reloadLibrary(); }} />{/key}
    {/if}

    <section>
      <details>
        <summary>Dateien verwalten</summary>
        <div class="stack manage">
          {#if img}
          <div><button type="button" class="btn" disabled={busy} onclick={renameImage}>Datei umbenennen</button></div>
          <form class="stack" onsubmit={moveImage}>
            <div class="form-grid">
              <label class="field"><span>In Ordner verschieben</span>
                <select bind:value={target} disabled={!!newFolder.trim()}>
                  <option value="">Ordner wählen</option>
                  {#each folders as f}<option value={f}>{f}</option>{/each}
                </select>
              </label>
              <label class="field"><span>oder neuer Ordner</span><input class="input" placeholder="Jessy Fraser" bind:value={newFolder} /></label>
            </div>
            <div><button class="btn" disabled={busy || !(target || newFolder.trim())}>Bild verschieben</button></div>
          </form>
          <div><button type="button" class="btn danger" disabled={busy} onclick={trashImage}><Icon name="trash" size={16} />Bild in den Papierkorb</button></div>
          <hr />
          {/if}
          <div><button type="button" class="btn" disabled={busy} onclick={renameFolder}>Ordner umbenennen</button></div>
        </div>
      </details>
    </section>

    <section>
      <h2>Karte löschen</h2>
      <p class="muted small">Verschiebt den ganzen Ordner mit allen Bildern und Angaben in den Papierkorb.</p>
      <div><button type="button" class="btn danger" disabled={busy} onclick={async () => { if (await mayLeave()) { editing = false; deleting = true; } }}><Icon name="trash" size={16} />Karte löschen …</button></div>
    </section>
  {/if}
</Viewer>
{#if deleting}<TrashCards keys={[key]} ondone={() => { deleting = false; closeOverlay(); }} onclose={() => (deleting = false)} />{/if}
{#if uploading && d}<UploadDialog preset={{ dir: Number(root), folder: d.folder }} onclose={uploaded} />{/if}

<style>
  .strip { display: flex; gap: 6px; padding: 8px 20px; overflow-x: auto; flex: none; }
  .strip button { flex: none; width: 60px; height: 60px; padding: 0; border: 0; border-radius: var(--r-img); background: none; cursor: pointer; opacity: 0.62; overflow: hidden; transition: opacity var(--ease); }
  .strip button:hover { opacity: 1; }
  .strip button[aria-current] { opacity: 1; outline: 2px solid var(--select); outline-offset: 2px; }
  .strip img { width: 100%; height: 100%; object-fit: cover; }
  .blank { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; min-height: 40dvh; background: var(--mat); color: var(--muted); }
  .file { display: flex; justify-content: space-between; gap: 12px; align-items: baseline; }
  .file .mono { overflow-wrap: anywhere; min-width: 0; }
  .manage { gap: 18px; }
  hr { width: 100%; margin: 0; border: 0; border-top: 1px solid var(--line); }
</style>
