<script>
  import { onMount } from "svelte";
  import { cardImage } from "../lib/api.js";
  import { uniq } from "../lib/labels.js";
  import { openOverlay } from "../lib/router.svelte.js";
  import { store, cardFilter as f, loadCards } from "../lib/store.svelte.js";
  import { fail } from "../lib/ui.svelte.js";
  import Filter from "../components/Filter.svelte";
  import Mark from "../components/Mark.svelte";
  import More from "../components/More.svelte";

  let limit = $state(120);
  const list = $derived(
    store.cards.filter((c) => (!f.category || f.category in c.by_category) && (!f.group || c.groups.includes(f.group)) &&
      `${c.title} ${c.role} ${c.tags}`.toLowerCase().includes(f.term.toLowerCase()))
  );
  // Mit Gruppen-Filter: eine Kachel je Bild der Gruppe, auch aus mehreren Ordnern.
  const groupTiles = $derived(f.group ? list.flatMap((c) => (c.group_images[f.group] || []).map((im) => ({ c, im }))) : null);

  onMount(() => loadCards().catch(fail));
  const open = (key, bild) => openOverlay(bild ? { karte: key, bild } : { karte: key });
</script>

<header class="toolbar">
  <h1>Kartei</h1>
  <span class="count">{groupTiles ? `${groupTiles.length} Bild(er) in „${f.group}“` : `${list.length} von ${store.cards.length}`}</span>
  <Filter label="Kategorie" bind:value={f.category} options={uniq(store.cards.flatMap((c) => Object.keys(c.by_category)))} />
  <Filter label="Gruppe" bind:value={f.group} options={uniq(store.cards.flatMap((c) => c.groups))} />
  <label class="field search"><span>Suche</span><input class="input" type="search" placeholder="Name, Rolle, Tags" bind:value={f.term} /></label>
</header>

{#if !store.cardsLoaded}
  <p class="empty">Wird geladen …</p>
{:else if !store.cards.length}
  <div class="empty">
    <h2>Noch keine Karten</h2>
    <p>Jeder Ordner mit Referenzbildern bekommt automatisch eine Karte. <a href="#/referenzen">Bilder hochladen</a></p>
  </div>
{:else if groupTiles}
  <div class="grid portraits">
    {#each groupTiles.slice(0, limit) as { c, im } (c.key + "/" + im.name)}
      <article class="tile">
        <button type="button" class="open" onclick={() => open(c.key, im.name)}>
          <span class="frame"><img loading="lazy" src={cardImage(c.key, im.name)} alt="" /></span>
          <span class="caption">
            <b title={im.title}>{im.title}</b>
            <span class="line muted">{c.title}</span>
            <span class="tags"><span class="tag">{c.category}</span><span class="tag group">{f.group}</span></span>
          </span>
        </button>
      </article>
    {:else}<p class="muted">Kein Bild passt zu diesen Filtern.</p>{/each}
  </div>
  <More total={groupTiles.length} bind:limit />
{:else}
  <div class="grid portraits">
    {#each list.slice(0, limit) as c (c.key)}
      {@const shown = f.category ? c.by_category[f.category]?.main_image : c.main_image}
      <article class="tile">
        <button type="button" class="open" onclick={() => open(c.key, f.category ? shown : "")}>
          <span class="frame"><img loading="lazy" src={cardImage(c.key, shown)} alt="" /></span>
          <span class="caption">
            <b title={c.title}>{c.title}</b>
            {#if c.role}<span class="line muted" title={c.role}>{c.role}</span>{/if}
            <span class="tags">
              {#each Object.entries(c.by_category) as [k, v]}<span class="tag">{k}, {v.n} {v.n === 1 ? "Bild" : "Bilder"}</span>{/each}
              {#each c.groups as g}<span class="tag group">{g}</span>{/each}
            </span>
            {#if !c.has_card}<Mark icon="pending" tone="warn" label="Karte noch leer" />{/if}
          </span>
        </button>
      </article>
    {:else}<p class="muted">Keine Karte passt zu diesen Filtern.</p>{/each}
  </div>
  <More total={list.length} bind:limit />
{/if}
