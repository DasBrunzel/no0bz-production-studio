<script>
  import { onMount } from "svelte";
  import { post, refImage } from "@lib/api.js";
  import { originLabel, uniq } from "@lib/labels.js";
  import { openRef } from "@lib/open.js";
  import { store, picked, refFilter as f, addRef, form, loadRefs } from "@lib/store.svelte.js";
  import { trashRefs } from "@lib/trash.js";
  import { fail, toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Badge from "../ui/Badge.svelte";
  import Button from "../ui/Button.svelte";
  import FilterSelect from "../ui/FilterSelect.svelte";
  import Input from "../ui/Input.svelte";
  import ClassifyDialog from "../references/ClassifyDialog.svelte";
  import UploadDialog from "../kartei/UploadDialog.svelte";

  let limit = $state(120);
  let groupName = $state("");
  let saving = $state(false);
  let upload = $state.raw(null); // Dateien fuer den Upload-Dialog, null = zu
  let classify = $state.raw(null); // Bilder fuer die Erkennung, null = zu
  let dragging = $state(false);

  const list = $derived(
    store.refs.filter((r) => (!f.category || r.category === f.category) && (!f.group || r.group === f.group) &&
      `${r.name} ${r.file} ${r.label} ${r.group}`.toLowerCase().includes(f.term.toLowerCase()))
  );
  const hiddenPicks = $derived.by(() => {
    const visible = new Set(list.map((r) => r.id));
    return [...picked].filter((id) => !visible.has(id)).length;
  });
  const inScene = $derived(new Set(form.refs.map((r) => r.id)));

  onMount(() => loadRefs().catch(fail));

  async function setGroup(group) {
    saving = true;
    try {
      const r = await post("/api/refs-group", { ids: [...picked], group });
      toast(group ? `${r.n} Bild(er) der Gruppe „${r.group}“ zugeordnet.` : `Gruppe bei ${r.n} Bild(ern) entfernt.`);
      picked.clear();
      groupName = "";
      await loadRefs();
    } catch (e) {
      fail(e);
    }
    saving = false;
  }

  async function trash() {
    saving = true;
    await trashRefs([...picked], hiddenPicks);
    saving = false;
  }

  const hasFiles = (e) => e.dataTransfer?.types.includes("Files");
  function drop(e) {
    if (!hasFiles(e)) return;
    e.preventDefault();
    dragging = false;
    if (!upload && !classify && store.info.upload_dirs.length) upload = [...e.dataTransfer.files];
  }
</script>

<svelte:window
  ondragover={(e) => { if (hasFiles(e)) { e.preventDefault(); dragging = !upload && !classify; } }}
  ondragleave={(e) => { if (!e.relatedTarget) dragging = false; }}
  ondrop={drop}
/>

<div class="mx-auto flex max-w-[88rem] flex-col gap-6">
  <header class="flex flex-col gap-4">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-3xl font-semibold tracking-tight">Referenzen</h1>
        <p class="text-muted tabular-nums">{list.length} von {store.refs.length} Bildern</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <Button disabled={!list.length} title="Kategorie und Gruppe für alle Bilder dieser Ansicht vorschlagen" onclick={() => (classify = list)}><Icon name="scan" size={16} />{list.length === 1 ? "1 Bild" : `${list.length} Bilder`} erkennen</Button>
        <Button variant="primary" disabled={!store.info.upload_dirs.length} onclick={() => (upload = [])}><Icon name="upload" size={16} />Hochladen</Button>
      </div>
    </div>
    <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:max-w-3xl">
      <FilterSelect label="Kategorie" bind:value={f.category} options={uniq(store.refs.map((r) => r.category))} />
      <FilterSelect label="Gruppe" bind:value={f.group} options={uniq(store.refs.filter((r) => !f.category || r.category === f.category).map((r) => r.group))} />
      <label class="col-span-full flex flex-col gap-1.5 sm:col-span-1">
        <span class="text-[13px] text-muted">Suche</span>
        <Input type="search" placeholder="Name, Ordner, Gruppe" bind:value={f.term} />
      </label>
    </div>
  </header>

  {#if !store.refs.length}
    <div class="max-w-[56ch] py-12">
      <h2 class="mb-1.5 text-lg font-semibold">Noch keine Referenzbilder</h2>
      {#if store.info.ref_dirs}
        <p class="text-muted">Lade Bilder hoch oder ziehe sie auf diese Seite.</p>
      {:else}
        <p class="text-muted">Trage in config/local.toml unter [paths] deine Ordner bei reference_dirs ein. Starte danach das Studio neu.</p>
      {/if}
    </div>
  {:else if !list.length}
    <p class="py-12 text-muted">Keine Referenz passt zu diesen Filtern.</p>
  {:else}
    <div class="grid grid-cols-2 gap-x-3 gap-y-5 sm:grid-cols-[repeat(auto-fill,minmax(200px,1fr))]">
      {#each list.slice(0, limit) as r (r.id)}
        <article class="group relative flex min-w-0 flex-col">
          <button type="button" class="block w-full p-0 text-left" onclick={() => openRef(r)}>
            <span class="relative block aspect-square overflow-hidden rounded-2xl border bg-mat transition-[border-color,transform] duration-200 ease-out-soft group-hover:-translate-y-0.5 {picked.has(r.id) ? 'border-accent shadow-[0_0_0_2px_var(--accent)]' : 'border-line group-hover:border-line-strong'}">
              <img loading="lazy" src={refImage(r.id)} alt="" class="size-full object-contain transition-transform duration-500 ease-out-soft group-hover:scale-[1.03]" />
            </span>
            <span class="flex min-w-0 flex-col gap-0.5 px-0.5 pt-2 text-[13px]">
              <b class="truncate font-medium" title={r.name}>{r.name}</b>
              <span class="truncate text-muted" title={r.label}>{r.label}</span>
              <span class="mt-1 flex flex-wrap gap-1">
                <Badge>{r.category}</Badge>
                {#if r.category === "Charakter" && originLabel(r.origin)}<Badge>{originLabel(r.origin)}</Badge>{/if}
                {#if r.group}<Badge tone="accent">{r.group}</Badge>{/if}
              </span>
            </span>
          </button>
          <label class="absolute top-0 left-0 cursor-pointer p-2.5" title="Für Gruppe oder Erkennung auswählen">
            <input type="checkbox" class="block size-5 cursor-pointer accent-accent drop-shadow" aria-label="{r.name} auswählen" checked={picked.has(r.id)} onchange={(e) => (e.currentTarget.checked ? picked.add(r.id) : picked.delete(r.id))} />
          </label>
          <Button size="sm" class="mt-2.5" disabled={inScene.has(r.id)} onclick={() => addRef(r)}>
            <Icon name={inScene.has(r.id) ? "check" : "plus"} size={16} />{inScene.has(r.id) ? "In der Szene" : "Zur Szene"}
          </Button>
        </article>
      {/each}
    </div>
    {#if list.length > limit}
      <div class="flex justify-center"><Button onclick={() => (limit += 120)}>Weitere anzeigen ({list.length - limit} übrig)</Button></div>
    {/if}
  {/if}
</div>

{#if picked.size}
  <form class="sticky bottom-4 z-10 mx-auto mt-6 flex max-w-fit flex-wrap items-center justify-center gap-2 rounded-2xl border border-line-strong bg-raised/95 p-3 shadow-glow backdrop-blur max-md:bottom-[calc(4.5rem+env(safe-area-inset-bottom))] max-md:max-w-full"
    onsubmit={(e) => { e.preventDefault(); if (groupName.trim()) setGroup(groupName.trim()); }}>
    <b class="mr-2 font-semibold tabular-nums max-md:w-full">{picked.size} ausgewählt{hiddenPicks ? `, davon ${hiddenPicks} ausgeblendet` : ""}</b>
    <Input class="!w-56 max-md:!w-full" list="groups" aria-label="Gruppenname" placeholder="Gruppe, z. B. Instrumente" maxlength="60" bind:value={groupName} />
    <datalist id="groups">{#each uniq(store.refs.map((r) => r.group)) as g}<option value={g}></option>{/each}</datalist>
    <Button type="submit" size="sm" variant="primary" disabled={saving || !groupName.trim()}>Gruppe setzen</Button>
    <Button size="sm" disabled={saving} onclick={() => setGroup("")}>Gruppe entfernen</Button>
    <Button size="sm" disabled={saving} onclick={() => (classify = store.refs.filter((r) => picked.has(r.id)))}><Icon name="scan" size={16} />Automatisch erkennen</Button>
    <Button size="sm" variant="danger" disabled={saving} onclick={trash}><Icon name="trash" size={16} />In den Papierkorb</Button>
    <Button size="sm" variant="ghost" onclick={() => picked.clear()}>Auswahl aufheben</Button>
  </form>
{/if}

{#if dragging}<div class="pointer-events-none fixed inset-3 z-20 flex flex-col items-center justify-center gap-2.5 rounded-2xl border-2 border-dashed border-accent bg-black/60 text-white md:left-[calc(var(--rail,16rem)+0.75rem)]"><Icon name="upload" size={28} /><b>Bilder hier ablegen</b></div>{/if}
{#if classify}<ClassifyDialog refs={classify} onclose={() => (classify = null)} />{/if}
{#if upload}<UploadDialog initial={upload} onclose={() => (upload = null)} />{/if}
