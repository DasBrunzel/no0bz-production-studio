<script>
  import { onMount } from "svelte";
  import { cardImage, refImage } from "@lib/api.js";
  import { CATEGORIES, images as imageCount, isModelFolder, originLabel, plural, uniq } from "@lib/labels.js";
  import { openRef } from "@lib/open.js";
  import { openOverlay } from "@lib/router.svelte.js";
  import { store, cardFilter as f, chosenCards, categories as configured, reloadLibrary } from "@lib/store.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Badge from "../ui/Badge.svelte";
  import Button from "../ui/Button.svelte";
  import Input from "../ui/Input.svelte";
  import Skeleton from "../ui/Skeleton.svelte";
  import NewCardDialog from "../kartei/NewCardDialog.svelte";
  import TrashCards from "../kartei/TrashCards.svelte";

  let creating = $state(false);
  let deleting = $state.raw(null); // Kartenschluessel, null = zu
  let limit = $state(120);
  onMount(reloadLibrary);

  // Karten sind benannte Ordner. Modellordner (flux2_klein_4b …) sind keine, ihre Bilder erscheinen einzeln.
  const cards = $derived(store.cards.filter((c) => !isModelFolder(c)));
  const cardKeys = $derived(new Set(cards.map((c) => c.key)));
  const cardKey = (r) => r.id.split("/").slice(0, 2).join("/");
  const hasCard = (r) => r.id.split("/").length === 3 && cardKeys.has(cardKey(r));

  const term = $derived(f.term.trim().toLowerCase());
  const cardHit = (c) => `${c.title} ${c.role} ${c.tags}`.toLowerCase().includes(term);
  const imageHit = (r) => `${r.name} ${r.file} ${r.label} ${r.group}`.toLowerCase().includes(term);

  const categories = $derived.by(() => {
    const all = uniq([...configured(), ...store.cards.map((c) => c.category), ...store.refs.map((r) => r.category)]);
    return [...CATEGORIES.filter((c) => all.includes(c)), ...all.filter((c) => !CATEGORIES.includes(c))];
  });
  const category = $derived(categories.includes(f.category) ? f.category : categories[0]);
  const images = $derived(store.refs.filter((r) => r.category === category && imageHit(r)));
  const groups = $derived(uniq(store.refs.filter((r) => r.category === category).map((r) => r.group)));
  const group = $derived(groups.includes(f.group) ? f.group : "");

  const shownCards = $derived(group ? [] : cards.filter((c) => c.category === category && cardHit(c)));
  // Charaktere: Karten zuerst, Gruppen nur auf Wunsch. Orte und Requisiten: nach Gruppen gegliedert.
  const sections = $derived.by(() => {
    if (group) return [{ title: group, list: images.filter((r) => r.group === group) }];
    const grouped = category === "Charakter" ? [] : groups.map((g) => ({ title: g, list: images.filter((r) => r.group === g) }));
    const rest = images.filter((r) => !hasCard(r) && (category === "Charakter" || !r.group));
    return [...grouped, { title: category === "Charakter" ? "Bilder ohne Karte" : "Ohne Gruppe", list: rest }].filter((s) => s.list.length);
  });
  const longest = $derived(Math.max(0, shownCards.length, ...sections.map((s) => s.list.length)));
  // Treffer je Reiter, damit die Suche auch zeigt, wo sonst etwas liegt
  const hits = (c) =>
    cards.filter((x) => x.category === c && cardHit(x)).length + store.refs.filter((r) => r.category === c && !hasCard(r) && imageHit(r)).length;

  const hiddenChosen = $derived.by(() => {
    const shown = new Set(shownCards.map((c) => c.key));
    return [...chosenCards].filter((k) => !shown.has(k)).length;
  });

  function choose(c) {
    f.category = c;
    f.group = "";
    limit = 120;
  }
  const gridCls = "grid grid-cols-2 gap-x-3 gap-y-5 sm:grid-cols-[repeat(auto-fill,minmax(190px,1fr))]";
  const frameCls = "relative block overflow-hidden rounded-2xl border border-line bg-mat transition-[border-color,transform] duration-200 ease-out-soft group-hover:-translate-y-0.5 group-hover:border-line-strong";
</script>

<div class="mx-auto flex max-w-[88rem] flex-col gap-6">
  <header class="flex flex-col gap-4">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <h1 class="text-3xl font-semibold tracking-tight">Kartei</h1>
      <div class="flex flex-wrap items-end gap-2">
        <label class="flex flex-col gap-1.5">
          <span class="text-[13px] text-muted">Suche</span>
          <Input type="search" class="w-64 max-md:w-full" placeholder="Name, Rolle, Tags, Gruppe" bind:value={f.term} />
        </label>
        <Button variant="primary" disabled={!configured().length} onclick={() => (creating = true)}><Icon name="plus" size={16} />Neue Karte</Button>
      </div>
    </div>
    {#if categories.length}
      <div class="flex gap-6 overflow-x-auto border-b border-line" role="group" aria-label="Kategorie">
        {#each categories as c (c)}
          <button type="button" aria-pressed={c === category} class="-mb-px flex-none cursor-pointer border-b-2 bg-transparent px-0 py-2.5 text-[15px] font-medium transition-colors {c === category ? 'border-accent text-fg' : 'border-transparent text-muted hover:text-fg'}" onclick={() => choose(c)}>
            {plural(c)} <span class="ml-0.5 font-normal text-muted tabular-nums">{hits(c)}</span>
          </button>
        {/each}
      </div>
    {/if}
  </header>

  {#if !store.cardsLoaded}
    <div class={gridCls}>{#each Array(6) as _, n (n)}<Skeleton class="aspect-[3/4]" />{/each}</div>
  {:else if !categories.length}
    <div class="max-w-[56ch] py-12">
      <h2 class="mb-1.5 text-lg font-semibold">Noch keine Karten</h2>
      <p class="text-muted">Richte zuerst unter <a class="text-fg underline" href="#/einstellungen">Einstellungen</a> einen Referenzordner ein.</p>
    </div>
  {:else}
    {#if groups.length}
      <div class="flex flex-wrap gap-1.5" role="group" aria-label="Gruppe">
        <button type="button" aria-pressed={!group} class="min-h-8 cursor-pointer rounded-full border px-3 py-1 transition-colors max-md:min-h-10 {!group ? 'border-accent bg-accent-soft font-semibold' : 'border-line hover:bg-hover'}" onclick={() => (f.group = "")}>Alle</button>
        {#each groups as g (g)}
          <button type="button" aria-pressed={g === group} class="min-h-8 cursor-pointer rounded-full border px-3 py-1 transition-colors max-md:min-h-10 {g === group ? 'border-accent bg-accent-soft font-semibold' : 'border-line hover:bg-hover'}" onclick={() => (f.group = g)}>
            {g} <span class="ml-0.5 font-normal text-muted tabular-nums">{images.filter((r) => r.group === g).length}</span>
          </button>
        {/each}
      </div>
    {/if}

    {#if shownCards.length}
      <section class="flex flex-col gap-3.5">
        {#if sections.length}<h2 class="text-[17px] font-semibold">Karten</h2>{/if}
        <div class={gridCls}>
          {#each shownCards.slice(0, limit) as c (c.key)}
            <article class="group relative min-w-0">
              <button type="button" class="block w-full p-0 text-left" onclick={() => openOverlay({ karte: c.key })}>
                <span class="{frameCls} aspect-[3/4] {chosenCards.has(c.key) ? '!border-accent shadow-[0_0_0_2px_var(--accent)]' : ''}">
                  {#if c.main_image}
                    <img loading="lazy" src={cardImage(c.key, c.main_image)} alt="" class="size-full object-cover transition-transform duration-500 ease-out-soft group-hover:scale-[1.03]" />
                  {:else}
                    <span class="flex size-full flex-col items-center justify-center gap-2.5 text-muted"><Icon name="card" size={30} />Noch kein Bild</span>
                  {/if}
                </span>
                <span class="flex min-w-0 flex-col gap-0.5 px-0.5 pt-2 text-[13px]">
                  <b class="truncate font-medium" title={c.title}>{c.title}</b>
                  {#if c.role}<span class="truncate text-muted" title={c.role}>{c.role}</span>{/if}
                  {#if c.n_images}<span class="text-muted">{imageCount(c.n_images)}</span>{/if}
                  {#if (c.category === "Charakter" && c.n_images && originLabel(c.origin)) || c.groups.length}
                    <span class="mt-1 flex flex-wrap gap-1">
                      {#if c.category === "Charakter" && c.n_images && originLabel(c.origin)}<Badge>{originLabel(c.origin)}</Badge>{/if}
                      {#each c.groups as g}<Badge tone="accent">{g}</Badge>{/each}
                    </span>
                  {/if}
                  {#if !c.has_card}<span class="text-xs text-muted">Karte nicht ausgefüllt</span>{/if}
                </span>
              </button>
              <label class="absolute top-0 left-0 cursor-pointer p-2.5" title="Karte auswählen">
                <input type="checkbox" class="block size-5 cursor-pointer accent-accent drop-shadow" aria-label="Karte {c.title} auswählen" checked={chosenCards.has(c.key)} onchange={(e) => (e.currentTarget.checked ? chosenCards.add(c.key) : chosenCards.delete(c.key))} />
              </label>
            </article>
          {/each}
        </div>
      </section>
    {/if}

    {#each sections as s (s.title)}
      <section class="flex flex-col gap-3.5">
        <h2 class="text-[17px] font-semibold">{s.title} <span class="ml-1 font-normal text-muted">{s.list.length}</span></h2>
        <div class={gridCls}>
          {#each s.list.slice(0, limit) as r (r.id)}
            <article class="group min-w-0">
              <button type="button" class="block w-full p-0 text-left" onclick={() => openRef(r)}>
                <span class="{frameCls} aspect-square"><img loading="lazy" src={refImage(r.id)} alt="" class="size-full object-contain transition-transform duration-500 ease-out-soft group-hover:scale-[1.03]" /></span>
                <span class="flex min-w-0 flex-col gap-0.5 px-0.5 pt-2 text-[13px]"><b class="truncate font-medium" title={r.name}>{r.name}</b><span class="truncate text-muted" title={r.label}>{r.label}</span></span>
              </button>
            </article>
          {/each}
        </div>
      </section>
    {/each}

    {#if !shownCards.length && !sections.length}
      <p class="py-12 text-muted">{term ? "Hier passt nichts zur Suche. Die Zahlen an den Kategorien zeigen, wo es Treffer gibt." : "Hier gibt es noch nichts. Lege eine neue Karte an oder lade unter Referenzen Bilder hoch."}</p>
    {/if}
    {#if longest > limit}
      <div class="flex justify-center"><Button onclick={() => (limit += 120)}>Weitere anzeigen ({longest - limit} übrig)</Button></div>
    {/if}
  {/if}
</div>

{#if chosenCards.size}
  <div class="sticky bottom-4 z-10 mx-auto mt-6 flex max-w-fit flex-wrap items-center justify-center gap-2 rounded-2xl border border-line-strong bg-raised/95 p-3 shadow-glow backdrop-blur max-md:bottom-[calc(4.5rem+env(safe-area-inset-bottom))] max-md:max-w-full">
    <b class="mr-2 font-semibold tabular-nums">{chosenCards.size} {chosenCards.size === 1 ? "Karte" : "Karten"} ausgewählt{hiddenChosen ? `, davon ${hiddenChosen} nicht in dieser Ansicht` : ""}</b>
    <Button size="sm" variant="danger" onclick={() => (deleting = [...chosenCards])}><Icon name="trash" size={16} />Ausgewählte Karten löschen …</Button>
    <Button size="sm" variant="ghost" onclick={() => chosenCards.clear()}>Auswahl aufheben</Button>
  </div>
{/if}

{#if deleting}<TrashCards keys={deleting} ondone={() => (deleting = null)} onclose={() => (deleting = null)} />{/if}
{#if creating}<NewCardDialog {category} onclose={() => (creating = false)} />{/if}
