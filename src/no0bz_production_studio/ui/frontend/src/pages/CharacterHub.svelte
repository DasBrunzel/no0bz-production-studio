<script>
  // Menuepunkt „Charakter“: Wahl Erwachsene / Kinder und Jugend. Die Trennung steht im Backend (zwei Module, getrennte Regeln);
  // diese Seite zeigt sie nur an.
  import { onMount } from "svelte";
  import { api, cardImage, resultImage } from "@lib/api.js";
  import { route } from "@lib/router.svelte.js";
  import { loadCards, store } from "@lib/store.svelte.js";
  import Button from "../ui/Button.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Page from "../ui/Page.svelte";
  import Section from "../ui/Section.svelte";
  import Segmented from "../ui/Segmented.svelte";
  import CharacterBuilder from "../character/CharacterBuilder.svelte";
  import CharacterEditor from "../character/CharacterEditor.svelte";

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
  const tile = "group flex flex-col overflow-hidden rounded-2xl border border-line bg-surface no-underline transition-[border-color,transform] duration-200 ease-out-soft hover:-translate-y-0.5 hover:border-accent";
</script>

<Page title="Charakter" max="max-w-5xl">
  <Segmented label="Bereich" value={mode} onchange={(v) => (mode = v)} options={[["adult", "Erwachsene"], ["minor", "Kinder und Jugend"]]} />

  {#if mode === "adult"}
    <div class="flex flex-col gap-2">
      <h2 class="text-lg font-semibold tracking-tight">Erwachsene</h2>
      <p>Figuren ab 18 Jahren. Erwachsenen-Inhalt ist nur bei erfundenen Figuren möglich (Herkunft „Erfundene Figur“ in der Karte), nie mit Fotos realer Personen.</p>
      <p class="text-muted">{n.adult} Karten mit Alter ab 18, {n.unknown} ohne Altersangabe.</p>
    </div>
  {:else}
    <div class="flex flex-col gap-2">
      <h2 class="text-lg font-semibold tracking-tight">Kinder und Jugend</h2>
      <p>Für Familiengeschichten, Märchen und Animation. Nur erfundene Figuren (Bilderbuch-Illustration oder Foto-Stil), immer vollständig bekleidet. Erwachsenen-Inhalt ist hier dauerhaft ausgeschlossen (kein Schalter), es gibt keinen Körperbau-Regler und keine Fotos von Kindern als Vorlage.</p>
      <p class="text-muted">{n.minor} Karten mit Alter unter 18.</p>
    </div>
  {/if}

  {#if route.params.editor}
    <CharacterEditor cardKey={route.params.editor} />
  {:else if route.params.figur}
    <CharacterBuilder draftId={route.params.figur} youth={route.params.bereich === "kinder"} />
  {:else if mode === "minor"}
    <Section title="Neue Figur aus einer Beschreibung">
      <p class="text-muted">Beschreibe eine erfundene Figur (Alter 4 bis 17), wähle aus Runden mit je vier Varianten und lege sie als Karte an. Danach erzeugst du Charakterbogen, Close-ups und Ausdrücke; jedes Ergebnis legst du selbst frei.</p>
      <div><Button variant="primary" href="#/charakter?figur=neu&bereich=kinder">Neue Figur</Button></div>
      {#if youthDrafts.length}
        <div class="grid grid-cols-[repeat(auto-fill,minmax(140px,1fr))] gap-3">
          {#each youthDrafts as x (x.id)}
            <a class={tile} href={x.card_key && !x.card_missing ? `#/charakter?editor=${encodeURIComponent(x.card_key)}&bereich=kinder` : `#/charakter?figur=${x.id}&bereich=kinder`}>
              {#if x.thumb}<img src={resultImage(x.thumb)} alt="" loading="lazy" class="aspect-[3/4] w-full bg-mat object-cover" />{/if}
              <span class="p-2 text-[13px]">{x.name}{x.card_missing ? " (Karte gelöscht)" : x.card_key ? " (fixiert)" : ` (${x.rounds} Runden)`}</span>
            </a>
          {/each}
        </div>
      {/if}
    </Section>
    {#if youthCards.length}
      <Section title="Referenzpaket">
        <p class="text-muted">Karten mit Alter unter 18 und Herkunft „Erfundene Figur“.</p>
        <div class="grid grid-cols-[repeat(auto-fill,minmax(140px,1fr))] gap-3">
          {#each youthCards as c (c.key)}
            <a class={tile} href="#/charakter?editor={encodeURIComponent(c.key)}&bereich=kinder">
              {#if c.main_image}<img src={cardImage(c.key, c.main_image)} alt="" loading="lazy" class="aspect-[3/4] w-full bg-mat object-cover" />{/if}
              <span class="p-2 text-[13px]">{c.title}</span>
            </a>
          {/each}
        </div>
      </Section>
    {/if}
  {:else}
    <Section title="Neue Figur aus einer Beschreibung">
      <p class="text-muted">Beschreibe eine erfundene erwachsene Figur, wähle aus Runden mit je vier Varianten und lege sie als Karte an. Danach erzeugst du das Referenzpaket.</p>
      <div><Button variant="primary" href="#/charakter?figur=neu">Neue Figur</Button></div>
      {#if adultDrafts.length}
        <div class="grid grid-cols-[repeat(auto-fill,minmax(140px,1fr))] gap-3">
          {#each adultDrafts as x (x.id)}
            <a class={tile} href={x.card_key && !x.card_missing ? `#/charakter?editor=${encodeURIComponent(x.card_key)}` : `#/charakter?figur=${x.id}`}>
              {#if x.thumb}<img src={resultImage(x.thumb)} alt="" loading="lazy" class="aspect-[3/4] w-full bg-mat object-cover" />{/if}
              <span class="p-2 text-[13px]">{x.name}{x.card_missing ? " (Karte gelöscht)" : x.card_key ? " (fixiert)" : ` (${x.rounds} Runden)`}</span>
            </a>
          {/each}
        </div>
      {/if}
    </Section>
    <Section title="Referenzpaket aus einem Foto">
      <p class="text-muted">Wähle eine Figur aus der Kartei. Der Editor erzeugt Schritt für Schritt Charakterbogen, Close-ups und Ausdrücke; jedes Ergebnis legst du selbst frei.</p>
      {#if editable.length}
        <div class="grid grid-cols-[repeat(auto-fill,minmax(140px,1fr))] gap-3">
          {#each editable as c (c.key)}
            <a class={tile} href="#/charakter?editor={encodeURIComponent(c.key)}">
              {#if c.main_image}<img src={cardImage(c.key, c.main_image)} alt="" loading="lazy" class="aspect-[3/4] w-full bg-mat object-cover" />{/if}
              <span class="p-2 text-[13px]">{c.title}</span>
            </a>
          {/each}
        </div>
      {:else}
        <p class="text-muted">Noch keine Figur in der Kartei. Lege sie unter <a class="text-fg underline" href="#/kartei">Kartei</a> an.</p>
      {/if}
    </Section>
  {/if}

  {#if mod}<div><Mark icon="shield" tone="ok" label="Regel im Backend: {mod.policy.content === 'sfw_only' ? 'nur jugendfrei' : 'Erwachsene (Mindestalter ' + (mod.policy.min_age ?? 18) + ')'}" /></div>{/if}

  <Note>Der Editor hat zwei Wege: neue Figur aus einer Beschreibung (Runden, Körperbau-Regler, Karte anlegen) und Referenzpaket aus einem Foto. Entwurf und Stand: docs/CHARAKTER_EDITOR.md. Figuren legst du in der <a class="underline" href="#/kartei">Kartei</a> an (Alter und Herkunft in der Karte).</Note>
</Page>
