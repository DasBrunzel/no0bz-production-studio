<script>
  import { onMount } from "svelte";
  import { post, refImage } from "../lib/api.js";
  import { images, uniq } from "../lib/labels.js";
  import { openRef } from "../lib/open.js";
  import { store, picked, refFilter as f, addRef, form, loadRefs, moveToTrash } from "../lib/store.svelte.js";
  import { ask, fail, toast } from "../lib/ui.svelte.js";
  import Filter from "../components/Filter.svelte";
  import Icon from "../components/Icon.svelte";
  import More from "../components/More.svelte";
  import ClassifyDialog from "../overlays/ClassifyDialog.svelte";
  import UploadDialog from "../overlays/UploadDialog.svelte";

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
    const ids = [...picked];
    const scene = form.refs.filter((r) => picked.has(r.id)).length;
    const jobs = store.job.state === "running" || store.queue.queued.length > 0;
    if (!(await ask({
      title: `${images(ids.length)} in den Papierkorb?`,
      text: (hiddenPicks ? `${hiddenPicks} davon ${hiddenPicks === 1 ? "ist" : "sind"} gerade durch Filter ausgeblendet. ` : "") +
        (scene ? `${images(scene)} davon ${scene === 1 ? "gehört" : "gehören"} zur aktuellen Szene. ` : "") +
        (jobs ? "Laufende oder wartende Aufträge mit diesen Bildern können danach fehlschlagen. " : "") +
        "Samt Begleitdateien wird alles in _papierkorb verschoben, nicht endgültig gelöscht.",
      confirm: "In den Papierkorb", danger: true,
    }))) return;
    saving = true;
    await moveToTrash("refs", ids);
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

<header class="toolbar">
  <h1>Referenzen</h1>
  <span class="count">{list.length} von {store.refs.length}</span>
  <Filter label="Kategorie" bind:value={f.category} options={uniq(store.refs.map((r) => r.category))} />
  <Filter label="Gruppe" bind:value={f.group} options={uniq(store.refs.filter((r) => !f.category || r.category === f.category).map((r) => r.group))} />
  <label class="field search"><span>Suche</span><input class="input" type="search" placeholder="Name, Ordner, Gruppe" bind:value={f.term} /></label>
  <button type="button" class="btn" disabled={!list.length} title="Kategorie und Gruppe für alle Bilder dieser Ansicht vorschlagen" onclick={() => (classify = list)}><Icon name="scan" />{list.length === 1 ? "1 Bild" : `${list.length} Bilder`} erkennen</button>
  <button type="button" class="btn primary" disabled={!store.info.upload_dirs.length} onclick={() => (upload = [])}><Icon name="upload" />Hochladen</button>
</header>

{#if !store.refs.length}
  <div class="empty">
    <h2>Noch keine Referenzbilder</h2>
    {#if store.info.ref_dirs}
      <p>Lade Bilder hoch oder ziehe sie auf diese Seite.</p>
    {:else}
      <p>Trage in config/local.toml unter [paths] deine Ordner bei reference_dirs ein. Starte danach das Studio neu.</p>
    {/if}
  </div>
{:else if !list.length}
  <p class="empty">Keine Referenz passt zu diesen Filtern.</p>
{:else}
  <div class="grid">
    {#each list.slice(0, limit) as r (r.id)}
      <article class="tile" class:selected={picked.has(r.id)}>
        <button type="button" class="open" onclick={() => openRef(r)}>
          <span class="frame"><img loading="lazy" src={refImage(r.id)} alt="" /></span>
          <span class="caption">
            <b title={r.name}>{r.name}</b>
            <span class="line muted" title={r.label}>{r.label}</span>
            <span class="tags"><span class="tag">{r.category}</span>{#if r.group}<span class="tag group">{r.group}</span>{/if}</span>
          </span>
        </button>
        <label class="pick" title="Für Gruppe oder Erkennung auswählen">
          <input type="checkbox" aria-label="{r.name} auswählen" checked={picked.has(r.id)} onchange={(e) => (e.currentTarget.checked ? picked.add(r.id) : picked.delete(r.id))} />
        </label>
        <button type="button" class="btn scene" disabled={inScene.has(r.id)} onclick={() => addRef(r)}>
          <Icon name={inScene.has(r.id) ? "check" : "plus"} size={16} />{inScene.has(r.id) ? "In der Szene" : "Zur Szene"}
        </button>
      </article>
    {/each}
  </div>
  <More total={list.length} bind:limit />
{/if}

{#if picked.size}
  <form class="bulk" onsubmit={(e) => { e.preventDefault(); if (groupName.trim()) setGroup(groupName.trim()); }}>
    <b>{picked.size} ausgewählt{hiddenPicks ? `, davon ${hiddenPicks} ausgeblendet` : ""}</b>
    <input class="input" list="groups" aria-label="Gruppenname" placeholder="Gruppe, z. B. Instrumente" maxlength="60" bind:value={groupName} />
    <datalist id="groups">{#each uniq(store.refs.map((r) => r.group)) as g}<option value={g}></option>{/each}</datalist>
    <button class="btn primary" disabled={saving || !groupName.trim()}>Gruppe setzen</button>
    <button type="button" class="btn" disabled={saving} onclick={() => setGroup("")}>Gruppe entfernen</button>
    <button type="button" class="btn" disabled={saving} onclick={() => (classify = store.refs.filter((r) => picked.has(r.id)))}><Icon name="scan" size={16} />Automatisch erkennen</button>
    <button type="button" class="btn danger" disabled={saving} onclick={trash}><Icon name="trash" size={16} />In den Papierkorb</button>
    <button type="button" class="btn quiet" onclick={() => picked.clear()}>Auswahl aufheben</button>
  </form>
{/if}

{#if dragging}<div class="drop"><Icon name="upload" size={28} /><b>Bilder hier ablegen</b></div>{/if}
{#if classify}<ClassifyDialog refs={classify} onclose={() => (classify = null)} />{/if}
{#if upload}<UploadDialog initial={upload} onclose={() => (upload = null)} />{/if}

<style>
  .tile { display: flex; flex-direction: column; }
  .pick { position: absolute; top: 0; left: 0; padding: 10px 14px 14px 10px; cursor: pointer; }
  .pick input { display: block; width: 20px; height: 20px; }
  .scene { margin-top: 10px; min-height: 34px; }
  .bulk .input { width: 230px; }
  .drop { position: fixed; inset: 12px 12px 12px calc(var(--rail) + 12px); z-index: 20; display: flex; flex-direction: column; gap: 10px; align-items: center; justify-content: center; border: 2px dashed var(--select); border-radius: 10px; background: var(--scrim); color: #fff; pointer-events: none; }
  @media (max-width: 760px) {
    .bulk b, .bulk .input { width: 100%; }
  }
</style>
