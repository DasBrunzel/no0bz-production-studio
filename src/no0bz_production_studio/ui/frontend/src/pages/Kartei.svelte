<script>
  import { onMount } from "svelte";
  import { cardImage, refImage } from "../lib/api.js";
  import { CATEGORIES, images as imageCount, isModelFolder, originLabel, plural, uniq } from "../lib/labels.js";
  import { openRef } from "../lib/open.js";
  import { openOverlay } from "../lib/router.svelte.js";
  import { store, cardFilter as f, chosenCards, categories as configured, reloadLibrary } from "../lib/store.svelte.js";
  import TrashCards from "../overlays/TrashCards.svelte";
  import NewCardDialog from "../overlays/NewCardDialog.svelte";
  import Icon from "../components/Icon.svelte";
  import More from "../components/More.svelte";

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
</script>

<header class="toolbar">
  <h1>Kartei</h1>
  <label class="field search"><span>Suche</span><input class="input" type="search" placeholder="Name, Rolle, Tags, Gruppe" bind:value={f.term} /></label>
  <button type="button" class="btn primary" disabled={!configured().length} onclick={() => (creating = true)}><Icon name="plus" />Neue Karte</button>
  <div class="tabs" role="group" aria-label="Kategorie">
    {#each categories as c (c)}
      <button type="button" aria-pressed={c === category} onclick={() => choose(c)}>{plural(c)} <span>{hits(c)}</span></button>
    {/each}
  </div>
</header>

{#if !store.cardsLoaded}
  <p class="empty">Wird geladen …</p>
{:else if !categories.length}
  <div class="empty">
    <h2>Noch keine Karten</h2>
    <p>Richte zuerst unter <a href="#/einstellungen">Einstellungen</a> einen Referenzordner ein.</p>
  </div>
{:else}
  {#if groups.length}
    <div class="chips" role="group" aria-label="Gruppe">
      <button type="button" aria-pressed={!group} onclick={() => (f.group = "")}>Alle</button>
      {#each groups as g (g)}
        <button type="button" aria-pressed={g === group} onclick={() => (f.group = g)}>{g} <span>{images.filter((r) => r.group === g).length}</span></button>
      {/each}
    </div>
  {/if}

  {#if shownCards.length}
    <section>
      {#if sections.length}<h2>Karten</h2>{/if}
      <div class="grid portraits">
        {#each shownCards.slice(0, limit) as c (c.key)}
          <article class="tile" class:selected={chosenCards.has(c.key)}>
            <button type="button" class="open" onclick={() => openOverlay({ karte: c.key })}>
              <span class="frame">
                {#if c.main_image}<img loading="lazy" src={cardImage(c.key, c.main_image)} alt="" />{:else}<span class="none"><Icon name="card" size={30} />Noch kein Bild</span>{/if}
              </span>
              <span class="caption">
                <b title={c.title}>{c.title}</b>
                {#if c.role}<span class="line muted" title={c.role}>{c.role}</span>{/if}
                {#if c.n_images}<span class="line muted">{imageCount(c.n_images)}</span>{/if}
                <span class="tags">{#if c.category === "Charakter" && c.n_images && originLabel(c.origin)}<span class="tag">{originLabel(c.origin)}</span>{/if}{#each c.groups as g}<span class="tag group">{g}</span>{/each}</span>
                {#if !c.has_card}<span class="line muted small">Karte nicht ausgefüllt</span>{/if}
              </span>
            </button>
            <label class="pick" title="Karte auswählen">
              <input type="checkbox" aria-label="Karte {c.title} auswählen" checked={chosenCards.has(c.key)} onchange={(e) => (e.currentTarget.checked ? chosenCards.add(c.key) : chosenCards.delete(c.key))} />
            </label>
          </article>
        {/each}
      </div>
    </section>
  {/if}

  {#each sections as s (s.title)}
    <section>
      <h2>{s.title} <span class="muted">{s.list.length}</span></h2>
      <div class="grid">
        {#each s.list.slice(0, limit) as r (r.id)}
          <article class="tile">
            <button type="button" class="open" onclick={() => openRef(r)}>
              <span class="frame"><img loading="lazy" src={refImage(r.id)} alt="" /></span>
              <span class="caption"><b title={r.name}>{r.name}</b><span class="line muted" title={r.label}>{r.label}</span></span>
            </button>
          </article>
        {/each}
      </div>
    </section>
  {/each}

  {#if !shownCards.length && !sections.length}
    <p class="empty">{term ? "Hier passt nichts zur Suche. Die Zahlen an den Kategorien zeigen, wo es Treffer gibt." : "Hier gibt es noch nichts. Lege eine neue Karte an oder lade unter Referenzen Bilder hoch."}</p>
  {/if}
  <More total={longest} bind:limit />
{/if}

{#if chosenCards.size}
  <div class="bulk">
    <b>{chosenCards.size} {chosenCards.size === 1 ? "Karte" : "Karten"} ausgewählt{hiddenChosen ? `, davon ${hiddenChosen} nicht in dieser Ansicht` : ""}</b>
    <button type="button" class="btn danger" onclick={() => (deleting = [...chosenCards])}><Icon name="trash" size={16} />Ausgewählte Karten löschen …</button>
    <button type="button" class="btn quiet" onclick={() => chosenCards.clear()}>Auswahl aufheben</button>
  </div>
{/if}

{#if deleting}<TrashCards keys={deleting} ondone={() => (deleting = null)} onclose={() => (deleting = null)} />{/if}
{#if creating}<NewCardDialog {category} onclose={() => (creating = false)} />{/if}

<style>
  .pick { position: absolute; top: 0; left: 0; padding: 10px 14px 14px 10px; cursor: pointer; }
  .pick input { display: block; width: 20px; height: 20px; }
  .none { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; height: 100%; color: var(--muted); }
  .tabs { order: 1; flex-basis: 100%; display: flex; gap: 26px; margin-bottom: -14px; overflow-x: auto; }
  .tabs button { flex: none; padding: 10px 0 11px; border: 0; border-bottom: 2px solid transparent; background: none; color: var(--muted); font-size: 15px; font-weight: 560; cursor: pointer; }
  .tabs button:hover { color: var(--text); }
  .tabs button[aria-pressed="true"] { color: var(--text); border-color: var(--select); }
  .tabs button:focus-visible { outline-offset: -2px; }
  .tabs span, .chips span { margin-left: 3px; color: var(--muted); font-weight: 450; font-variant-numeric: tabular-nums; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 24px; }
  .chips button { min-height: 32px; padding: 4px 12px; border: 1px solid var(--line); border-radius: 16px; background: none; cursor: pointer; }
  .chips button:hover { background: var(--hover); }
  .chips button[aria-pressed="true"] { background: var(--hover); border-color: var(--select); font-weight: 600; }
  section + section { margin-top: 40px; }
  section h2 { margin-bottom: 14px; font-size: 17px; }
  section h2 span { margin-left: 4px; font-weight: 450; }
  @media (max-width: 760px) {
    .tabs { gap: 20px; }
    .chips button { min-height: 40px; border-radius: 20px; }
  }
</style>
