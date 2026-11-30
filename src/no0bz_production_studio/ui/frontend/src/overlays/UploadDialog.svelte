<script>
  import { api, qs } from "../lib/api.js";
  import { uniq } from "../lib/labels.js";
  import { store, reloadLibrary } from "../lib/store.svelte.js";
  import { toast } from "../lib/ui.svelte.js";
  import Dialog from "../components/Dialog.svelte";
  import Icon from "../components/Icon.svelte";
  import Note from "../components/Note.svelte";

  // preset: { dir, folder } belegt das Ziel vor
  let { initial = [], preset, onclose } = $props();
  let nextId = 0;
  const wrap = (list) => [...list].map((file) => ({ id: nextId++, file, error: "" }));
  // svelte-ignore state_referenced_locally
  let files = $state.raw(wrap(initial));
  // svelte-ignore state_referenced_locally
  let dir = $state(preset?.dir ?? 0);
  // svelte-ignore state_referenced_locally
  let folder = $state(preset?.folder ?? "");
  let done = $state(-1); // -1 = kein Upload aktiv
  let total = $state(0);

  const busy = $derived(done >= 0);
  const folders = $derived(
    uniq(store.refs.map((r) => r.folder.split("/")).filter((p) => p.length === 2 && p[0] === store.info.upload_dirs[dir]).map((p) => p[1].replaceAll("-", " ")))
  );

  async function submit(e) {
    e.preventDefault();
    const queue = files;
    total = queue.length;
    done = 0;
    const failed = [];
    let target = "";
    for (const item of queue) {
      try {
        const r = await api("/api/upload?" + qs({ dir_index: dir, folder: folder.trim(), filename: item.file.name }), {
          method: "POST",
          headers: { "Content-Type": "application/octet-stream" },
          body: item.file,
        });
        target = r.folder;
      } catch (err) {
        failed.push({ ...item, error: err.message });
      }
      done++;
    }
    const ok = total - failed.length;
    files = failed; // Nur Fehlgeschlagenes bleibt stehen, damit nichts doppelt hochgeladen wird.
    if (ok) {
      toast(`${ok} von ${total} Bild(ern) in „${target}“ abgelegt.`);
      await reloadLibrary();
    }
    done = -1;
    if (!failed.length) onclose();
  }
  const close = () => !busy && onclose();
</script>

<Dialog label="Referenzbilder hochladen" onclose={close}>
  <form class="stack" onsubmit={submit}>
    <h2>Referenzbilder hochladen</h2>
    <label class="zone" ondragover={(e) => e.preventDefault()}
      ondrop={(e) => { e.preventDefault(); e.stopPropagation(); if (!busy) files = [...files, ...wrap(e.dataTransfer.files)]; }}>
      <Icon name="upload" size={22} />
      <span><b>Bilder auswählen</b> oder hierher ziehen</span>
      <span class="muted small">PNG, JPG oder WebP, je bis 50 MB</span>
      <input type="file" accept="image/png,image/jpeg,image/webp" multiple disabled={busy}
        onchange={(e) => { files = [...files, ...wrap(e.currentTarget.files)]; e.currentTarget.value = ""; }} />
    </label>
    {#if files.length}
      <ul>
        {#each files as item (item.id)}
          <li>
            <div class="file">
              <span class="mono">{item.file.name}</span>
              <button type="button" class="btn quiet icon" aria-label="{item.file.name} entfernen" disabled={busy} onclick={() => (files = files.filter((x) => x !== item))}><Icon name="x" size={14} /></button>
            </div>
            {#if item.error}<Note tone="bad">{item.error}</Note>{/if}
          </li>
        {/each}
      </ul>
    {/if}
    <label class="field"><span>Ziel</span>
      <select bind:value={dir} disabled={busy}>{#each store.info.upload_dirs as n, i}<option value={i}>{n}</option>{/each}</select>
    </label>
    <label class="field">
      <span>Ordner oder Name</span>
      <input class="input" list="folders" placeholder="Jessy Fraser" disabled={busy} bind:value={folder} />
      <datalist id="folders">{#each folders as n}<option value={n}></option>{/each}</datalist>
      <small class="muted">Aus Leerzeichen werden Bindestriche: Jessy-Fraser</small>
    </label>
    <p class="muted small">Die Bilder werden kopiert. Bestehende Dateien bleiben erhalten, bei gleichem Namen wird _02 angehängt.</p>
    <div class="row buttons">
      <button type="button" class="btn" disabled={busy} onclick={close}>Abbrechen</button>
      <button class="btn primary" disabled={busy || !files.length || !folder.trim()}>
        {busy ? `${done} von ${total} …` : files.length > 1 ? `${files.length} Bilder hochladen` : "Hochladen"}
      </button>
    </div>
  </form>
</Dialog>

<style>
  .zone { position: relative; display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 26px 16px; border: 1px dashed var(--field); border-radius: var(--r); text-align: center; cursor: pointer; }
  .zone:hover { background: var(--hover); }
  .zone:focus-within { outline: 2px solid var(--select); outline-offset: 2px; }
  .zone input { position: absolute; inset: 0; width: 100%; opacity: 0; cursor: pointer; }
  ul { margin: 0; padding: 0; list-style: none; max-height: 200px; overflow-y: auto; }
  .file { display: flex; align-items: center; gap: 8px; }
  .file span { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .file .btn { width: 32px; min-height: 32px; }
  .buttons { justify-content: flex-end; }
</style>
