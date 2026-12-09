<script>
  import { api, qs } from "@lib/api.js";
  import { uniq } from "@lib/labels.js";
  import { store, reloadLibrary } from "@lib/store.svelte.js";
  import { toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Note from "../ui/Note.svelte";
  import Select from "../ui/Select.svelte";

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
  <form class="flex flex-col gap-4" onsubmit={submit}>
    <h2 class="text-lg font-semibold tracking-tight">Referenzbilder hochladen</h2>
    <label class="relative flex cursor-pointer flex-col items-center gap-1.5 rounded-2xl border border-dashed border-line-strong px-4 py-7 text-center transition-colors hover:bg-hover focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-accent" ondragover={(e) => e.preventDefault()}
      ondrop={(e) => { e.preventDefault(); e.stopPropagation(); if (!busy) files = [...files, ...wrap(e.dataTransfer.files)]; }}>
      <Icon name="upload" size={22} />
      <span><b>Bilder auswählen</b> oder hierher ziehen</span>
      <span class="text-[12.5px] text-muted">PNG, JPG oder WebP, je bis 50 MB</span>
      <input class="absolute inset-0 size-full cursor-pointer opacity-0" type="file" accept="image/png,image/jpeg,image/webp" multiple disabled={busy}
        onchange={(e) => { files = [...files, ...wrap(e.currentTarget.files)]; e.currentTarget.value = ""; }} />
    </label>
    {#if files.length}
      <ul class="m-0 max-h-52 list-none overflow-y-auto p-0">
        {#each files as item (item.id)}
          <li>
            <div class="flex items-center gap-2">
              <span class="min-w-0 flex-1 truncate font-mono text-[12.5px]">{item.file.name}</span>
              <Button variant="ghost" size="icon" class="size-8" aria-label="{item.file.name} entfernen" disabled={busy} onclick={() => (files = files.filter((x) => x !== item))}><Icon name="x" size={14} /></Button>
            </div>
            {#if item.error}<Note tone="bad">{item.error}</Note>{/if}
          </li>
        {/each}
      </ul>
    {/if}
    <Field label="Ziel">
      <Select bind:value={dir} disabled={busy}>{#each store.info.upload_dirs as n, i}<option value={i}>{n}</option>{/each}</Select>
    </Field>
    <Field label="Ordner oder Name" hint="Aus Leerzeichen werden Bindestriche: Jessy-Fraser">
      <Input list="folders" placeholder="Jessy Fraser" disabled={busy} bind:value={folder} />
      <datalist id="folders">{#each folders as n}<option value={n}></option>{/each}</datalist>
    </Field>
    <p class="text-[12.5px] text-muted">Die Bilder werden kopiert. Bestehende Dateien bleiben erhalten, bei gleichem Namen wird _02 angehängt.</p>
    <div class="flex justify-end gap-2">
      <Button disabled={busy} onclick={close}>Abbrechen</Button>
      <Button type="submit" variant="primary" disabled={busy || !files.length || !folder.trim()}>
        {busy ? `${done} von ${total} …` : files.length > 1 ? `${files.length} Bilder hochladen` : "Hochladen"}
      </Button>
    </div>
  </form>
</Dialog>
