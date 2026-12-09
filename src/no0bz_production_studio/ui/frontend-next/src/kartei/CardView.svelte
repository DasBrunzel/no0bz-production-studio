<script>
  import { tick } from "svelte";
  import { api, cardImage, post, put, qs } from "@lib/api.js";
  import { CARD_FIELDS, originLabel } from "@lib/labels.js";
  import { viewerKeys } from "@lib/keys.js";
  import { closeOverlay, swapOverlay } from "@lib/router.svelte.js";
  import { remember } from "@lib/targets.js";
  import { store, addRef, form, reloadLibrary } from "@lib/store.svelte.js";
  import { ask, fail, mayLeave, toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Facts from "../ui/Facts.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Section from "../ui/Section.svelte";
  import Select from "../ui/Select.svelte";
  import Stage from "../ui/Stage.svelte";
  import Viewer from "../ui/Viewer.svelte";
  import CardEdit from "./CardEdit.svelte";
  import ImageInfo from "./ImageInfo.svelte";
  import TrashCards from "./TrashCards.svelte";
  import UploadDialog from "./UploadDialog.svelte";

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
    <div class="flex flex-none gap-1.5 overflow-x-auto px-5 py-2" bind:this={stripEl}>
      {#each d.images as i (i.name)}
        <button type="button" class="size-[60px] flex-none cursor-pointer overflow-hidden rounded-lg border-0 bg-transparent p-0 transition-opacity hover:opacity-100 {i === img ? 'opacity-100 outline-2 outline-offset-2 outline-accent' : 'opacity-60'}"
          aria-label={i.info.title || i.name} title={i.name} aria-current={i === img ? "true" : undefined} onclick={() => show(i.name)}>
          <img loading="lazy" src={cardImage(key, i.name)} alt="" class="size-full object-cover" />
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
    <div class="flex min-h-[40dvh] flex-col items-center justify-center gap-3 bg-mat text-muted">{#if d}<Icon name="card" size={40} /><span>Noch kein Bild</span>{/if}</div>
  {/if}
{/snippet}

<Viewer label="Karte" title={d?.fields.display_name || key.split("/")[1]} onclose={closeOverlay} onkeydown={keys} {stage}>
  {#if error}
    <Note tone="bad">{error}</Note>
  {:else if !d}
    <p class="text-muted">Wird geladen …</p>
  {:else}
    <Section>
      {#if editing}
        <CardEdit card={d} onsaved={saved} oncancel={() => (editing = false)} />
      {:else}
        <Facts>
          {#if originLabel(d.fields.origin_effective)}<dt>Herkunft</dt><dd>{d.fields.origin_effective === "fictional" ? "Erfundene Figur" : d.fields.origin ? "Foto einer realen Person" : "Keine Angabe, gilt als Foto einer realen Person"}</dd>{/if}
          {#each filled as [k, label]}<dt>{label.replace(/ \(.*/, "")}</dt><dd>{d.fields[k]}</dd>{/each}
        </Facts>
        {#if filled.length < 2}<p class="text-muted">Noch keine Angaben zu Aussehen, Outfit oder Rolle.</p>{/if}
        <div><Button onclick={() => (editing = true)}>Karte bearbeiten</Button></div>
      {/if}
    </Section>

    <Section title="Bilder hinzufügen">
      <div class="flex flex-wrap gap-2">
        <Button variant={img ? "secondary" : "primary"} onclick={() => (uploading = true)}><Icon name="upload" size={16} />Bilder hochladen</Button>
        <Button onclick={generateFor}><Icon name="create" size={16} />Bild für diese Karte erzeugen</Button>
      </div>
      <p class="text-[12.5px] text-muted">Beim Erzeugen wird der Kartenname als Projekt eingestellt. Legst du ein Ergebnis später als Referenz ab, sind Name und Kategorie dieser Karte schon eingetragen.</p>
    </Section>

    {#if img}
      <Section>
        <div class="flex items-baseline justify-between gap-3">
          <span class="min-w-0 font-mono text-[12.5px] [overflow-wrap:anywhere]">{img.name}</span>
          {#if isMain}<Mark icon="check" tone="ok" label="Hauptbild" />{/if}
        </div>
        <div class="flex flex-wrap gap-2">
          {#if ref}<Button onclick={() => addRef(ref)}><Icon name="plus" size={16} />Zur Szene</Button>{/if}
          {#if !isMain}<Button disabled={busy} onclick={setMain}>Als Hauptbild</Button>{/if}
        </div>
        <Field label="Kategorie dieses Bildes (verschiebt das Bild)">
          <Select value={d.fields.category} disabled={busy} onchange={changeCategory}>
            {#each d.categories as c}<option value={c}>{c}</option>{/each}
          </Select>
        </Field>
      </Section>

      {#key img}<ImageInfo cardKey={key} image={img} onsaved={(data) => { d = data; reloadLibrary(); }} />{/key}
    {/if}

    <Section>
      <details>
        <summary class="cursor-pointer py-1 font-semibold hover:text-accent">Dateien verwalten</summary>
        <div class="mt-3 flex flex-col gap-5">
          {#if img}
            <div><Button disabled={busy} onclick={renameImage}>Datei umbenennen</Button></div>
            <form class="flex flex-col gap-3" onsubmit={moveImage}>
              <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
                <Field label="In Ordner verschieben">
                  <Select bind:value={target} disabled={!!newFolder.trim()}>
                    <option value="">Ordner wählen</option>
                    {#each folders as f}<option value={f}>{f}</option>{/each}
                  </Select>
                </Field>
                <Field label="oder neuer Ordner"><Input placeholder="Jessy Fraser" bind:value={newFolder} /></Field>
              </div>
              <div><Button type="submit" disabled={busy || !(target || newFolder.trim())}>Bild verschieben</Button></div>
            </form>
            <div><Button variant="danger" disabled={busy} onclick={trashImage}><Icon name="trash" size={16} />Bild in den Papierkorb</Button></div>
            <hr class="m-0 w-full border-0 border-t border-line" />
          {/if}
          <div><Button disabled={busy} onclick={renameFolder}>Ordner umbenennen</Button></div>
        </div>
      </details>
    </Section>

    <Section title="Karte löschen">
      <p class="text-[12.5px] text-muted">Verschiebt den ganzen Ordner mit allen Bildern und Angaben in den Papierkorb.</p>
      <div><Button variant="danger" disabled={busy} onclick={async () => { if (await mayLeave()) { editing = false; deleting = true; } }}><Icon name="trash" size={16} />Karte löschen …</Button></div>
    </Section>
  {/if}
</Viewer>
{#if deleting}<TrashCards keys={[key]} ondone={() => { deleting = false; closeOverlay(); }} onclose={() => (deleting = false)} />{/if}
{#if uploading && d}<UploadDialog preset={{ dir: Number(root), folder: d.folder }} onclose={uploaded} />{/if}
