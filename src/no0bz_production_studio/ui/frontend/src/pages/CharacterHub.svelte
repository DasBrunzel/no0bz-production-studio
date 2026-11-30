<script>
  // Menuepunkt „Charakter“: Wahl Erwachsene / Kinder und Jugend. Die Trennung steht im Backend (zwei Module, getrennte Regeln);
  // diese Seite zeigt sie nur an. Der Editor wird spaeter gemeinsam gebaut.
  import { onMount } from "svelte";
  import { api } from "../lib/api.js";
  import { loadCards, store } from "../lib/store.svelte.js";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import Segmented from "../components/Segmented.svelte";

  let mode = $state("adult");
  let mods = $state.raw([]);
  onMount(async () => {
    try { mods = await api("/api/modules"); } catch {}
    if (!store.cardsLoaded) loadCards().catch(() => {});
  });
  const mod = $derived(mods.find((m) => m.id === (mode === "adult" ? "character" : "character_youth")));
  const cards = $derived(store.cards.filter((c) => c.category === "Charakter" && !c.is_model_folder));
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
      <p>Für Familiengeschichten, Märchen und Animation. Nur erfundene Figuren, Erwachsenen-Inhalt ist hier dauerhaft ausgeschlossen (kein Schalter).</p>
      <p class="muted">{n.minor} Karten mit Alter unter 18. Erzeugt wird erst, wenn ein Workflow ausdrücklich für diesen Bereich freigegeben ist; derzeit ist keiner freigegeben.</p>
    </section>
  {/if}

  {#if mod}<div class="row"><Mark icon="shield" tone="ok" label="Regel im Backend: {mod.policy.content === 'sfw_only' ? 'nur jugendfrei' : 'Erwachsene (Mindestalter ' + (mod.policy.min_age ?? 18) + ')'}" /></div>{/if}

  <Note>Der Charakter-Editor mit Varianten-Runden, Reglern und Referenzpaket ist noch nicht gebaut; er wird gemeinsam mit dir in einem eigenen Arbeitsschritt entwickelt. Bis dahin legst du Figuren in der <a href="#/kartei">Kartei</a> an (Alter und Herkunft in der Karte).</Note>
</div>

<style>
  .page { max-width: 760px; }
</style>
