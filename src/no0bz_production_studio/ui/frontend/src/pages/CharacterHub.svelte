<script>
  // Menuepunkt „Charakter“: Wahl Erwachsene / Kinder und Jugend. Die Trennung steht im Backend (zwei Module, getrennte Regeln);
  // diese Seite zeigt sie nur an. Der Editor wird spaeter gemeinsam gebaut.
  import { onMount } from "svelte";
  import { api, cardImage, resultImage } from "../lib/api.js";
  import { route } from "../lib/router.svelte.js";
  import CharacterEditor from "../components/CharacterEditor.svelte";
  import CharacterBuilder from "../components/CharacterBuilder.svelte";
  import { loadCards, store } from "../lib/store.svelte.js";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import Segmented from "../components/Segmented.svelte";

  let mode = $state(route.params.bereich === "kinder" ? "minor" : "adult");
  let mods = $state.raw([]);
  let drafts = $state.raw([]);
  onMount(async () => {
    try { mods = await api("/api/modules"); } catch {}
    if (!store.cardsLoaded) loadCards().catch(() => {});
    try { drafts = await api("/api/character/drafts"); } catch {}
  });
  const mod = $derived(mods.find((m) => m.id === (mode === "adult" ? "character" : "character_youth")));
  const cards = $derived(store.cards.filter((c) => c.category === "Charakter" && !c.is_model_folder));
  const editable = $derived(cards.filter((c) => c.age_mode !== "minor"));
  const youthCards = $derived(cards.filter((c) => c.age_mode === "minor"));
  const adultDrafts = $derived(drafts.filter((x) => x.mode !== "youth"));
  const youthDrafts = $derived(drafts.filter((x) => x.mode === "youth"));
  const n = $derived({
    adult: cards.filter((c) => c.age_mode === "adult").length,
    minor: cards.filter((c) => c.age_mode === "minor").length,
    unknown: cards.filter((c) => !c.age_mode || c.age_mode === "unspecified").length,
  });
</script>

<header class="toolbar"><h1>Charakter</h1></header>

<div class="page stack">
  <Segmented label="Bereich" value={mode} onchange={(v) => (mode = v)} options={[["adult", "Erwachsene"], ["minor", "Kinder und Jugend"]]} />

  {#if mode === "adult"}
    <section class="stack">
      <h2>Erwachsene</h2>
      <p>Figuren ab 18 Jahren. Erwachsenen-Inhalt ist nur bei erfundenen Figuren möglich (Herkunft „Erfundene Figur“ in der Karte), nie mit Fotos realer Personen.</p>
      <p class="muted">{n.adult} Karten mit Alter ab 18, {n.unknown} ohne Altersangabe.</p>
    </section>
  {:else}
    <section class="stack">
      <h2>Kinder und Jugend</h2>
      <p>Für Familiengeschichten, Märchen und Animation. Nur erfundene Figuren (Bilderbuch-Illustration oder Foto-Stil), immer vollständig bekleidet. Erwachsenen-Inhalt ist hier dauerhaft ausgeschlossen (kein Schalter), es gibt keinen Körperbau-Regler und keine Fotos von Kindern als Vorlage.</p>
      <p class="muted">{n.minor} Karten mit Alter unter 18.</p>
    </section>
  {/if}

  {#if route.params.editor}
    <CharacterEditor cardKey={route.params.editor} />
  {:else if route.params.figur}
    <CharacterBuilder draftId={route.params.figur} youth={route.params.bereich === "kinder"} />
  {:else if mode === "minor"}
    <section class="stack">
      <h2>Neue Figur aus einer Beschreibung</h2>
      <p class="muted">Beschreibe eine erfundene Figur (Alter 4 bis 17), wähle aus Runden mit je vier Varianten und lege sie als Karte an. Danach erzeugst du Charakterbogen, Close-ups und Ausdrücke; jedes Ergebnis legst du selbst frei.</p>
      <div class="row"><a class="btn primary" href="#/charakter?figur=neu&bereich=kinder">Neue Figur</a></div>
      {#if youthDrafts.length}
        <div class="cards">
          {#each youthDrafts as x (x.id)}
            <a class="card" href={x.card_key ? `#/charakter?editor=${encodeURIComponent(x.card_key)}&bereich=kinder` : `#/charakter?figur=${x.id}&bereich=kinder`}>
              {#if x.thumb}<img src={resultImage(x.thumb)} alt="" loading="lazy" />{/if}
              <span>{x.name}{x.card_key ? " (fixiert)" : ` (${x.rounds} Runden)`}</span>
            </a>
          {/each}
        </div>
      {/if}
    </section>
    {#if youthCards.length}
      <section class="stack">
        <h2>Referenzpaket</h2>
        <p class="muted">Karten mit Alter unter 18 und Herkunft „Erfundene Figur“.</p>
        <div class="cards">
          {#each youthCards as c (c.key)}
            <a class="card" href="#/charakter?editor={encodeURIComponent(c.key)}&bereich=kinder">
              {#if c.main_image}<img src={cardImage(c.key, c.main_image)} alt="" loading="lazy" />{/if}
              <span>{c.title}</span>
            </a>
          {/each}
        </div>
      </section>
    {/if}
  {:else if mode === "adult"}
    {#if false}{:else}
      <section class="stack">
        <h2>Neue Figur aus einer Beschreibung</h2>
        <p class="muted">Beschreibe eine erfundene erwachsene Figur, wähle aus Runden mit je vier Varianten und lege sie als Karte an. Danach erzeugst du das Referenzpaket.</p>
        <div class="row">
          <a class="btn primary" href="#/charakter?figur=neu">Neue Figur</a>
        </div>
        {#if adultDrafts.length}
          <div class="cards">
            {#each adultDrafts as x (x.id)}
              <a class="card" href={x.card_key ? `#/charakter?editor=${encodeURIComponent(x.card_key)}` : `#/charakter?figur=${x.id}`}>
                {#if x.thumb}<img src={resultImage(x.thumb)} alt="" loading="lazy" />{/if}
                <span>{x.name}{x.card_key ? " (fixiert)" : ` (${x.rounds} Runden)`}</span>
              </a>
            {/each}
          </div>
        {/if}
      </section>
      <section class="stack">
        <h2>Referenzpaket aus einem Foto</h2>
        <p class="muted">Wähle eine Figur aus der Kartei. Der Editor erzeugt Schritt für Schritt Charakterbogen, Close-ups und Ausdrücke; jedes Ergebnis legst du selbst frei.</p>
        {#if editable.length}
          <div class="cards">
            {#each editable as c (c.key)}
              <a class="card" href="#/charakter?editor={encodeURIComponent(c.key)}">
                {#if c.main_image}<img src={cardImage(c.key, c.main_image)} alt="" loading="lazy" />{/if}
                <span>{c.title}</span>
              </a>
            {/each}
          </div>
        {:else}
          <p class="muted">Noch keine Figur in der Kartei. Lege sie unter <a href="#/kartei">Kartei</a> an.</p>
        {/if}
      </section>
    {/if}
  {/if}

  {#if mod}<div class="row"><Mark icon="shield" tone="ok" label="Regel im Backend: {mod.policy.content === 'sfw_only' ? 'nur jugendfrei' : 'Erwachsene (Mindestalter ' + (mod.policy.min_age ?? 18) + ')'}" /></div>{/if}

  <Note>Der Editor hat zwei Wege: neue Figur aus einer Beschreibung (Runden, Körperbau-Regler, Karte anlegen) und Referenzpaket aus einem Foto. Entwurf und Stand: docs/CHARAKTER_EDITOR.md. Figuren legst du in der <a href="#/kartei">Kartei</a> an (Alter und Herkunft in der Karte).</Note>
</div>

<style>
  .page { max-width: 900px; }
  .cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(130px, 1fr)); gap: 12px; }
  .card { display: flex; flex-direction: column; gap: 6px; text-decoration: none; color: var(--text); border: 1px solid var(--line); border-radius: var(--r); overflow: hidden; background: var(--surface); }
  .card:hover { border-color: var(--select); }
  .card img { width: 100%; aspect-ratio: 3 / 4; object-fit: cover; background: var(--mat); }
  .card span { padding: 0 8px 8px; font-size: 13px; }
</style>
