<script>
  // Charakter-Editor, Stufe 1: Referenzpaket aus einem Foto, Schritt fuer Schritt. Freigeben nur per Klick.
  import { onMount } from "svelte";
  import { api, cardImage, post, resultImage } from "../lib/api.js";
  import { duration, phaseLabel } from "../lib/labels.js";
  import { openOverlay } from "../lib/router.svelte.js";
  import { loadCards, store, watch } from "../lib/store.svelte.js";
  import { ask, fail, toast } from "../lib/ui.svelte.js";
  import Icon from "./Icon.svelte";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let { cardKey } = $props();
  let s = $state.raw(null);
  let error = $state("");
  let photo = $state("");
  let busy = $state("");
  let background = $state("");
  let details = $state("");
  let expressions = $state(["", "", "", ""]);

  async function load() {
    try {
      const d = await api("/api/character/editor?key=" + encodeURIComponent(cardKey));
      s = d;
      if (!photo) photo = d.photo || d.images[0] || "";
      if (!background) background = d.defaults.background;
      if (!expressions[0]) expressions = [...d.defaults.expressions];
      error = "";
    } catch (e) {
      error = e.message;
    }
  }
  onMount(() => {
    load();
    const t = setInterval(() => s?.steps.some((x) => x.status === "running") && load(), 3000);
    return () => clearInterval(t);
  });
  $effect(() => {
    cardKey;
    s = null;
    photo = "";
    load();
  });

  const running = (step) => store.job.state === "running" && store.job.summary?.editor?.step === step.id && store.job.summary.editor.key === cardKey;
  async function start(step) {
    busy = step.id;
    try {
      s = await post("/api/character/editor/start", { key: cardKey, step: step.id, photo, background, details, expressions });
      await watch();
      toast(`${step.title} gestartet (ca. ${step.minutes} Minuten).`);
    } catch (e) {
      fail(e);
    }
    busy = "";
  }
  async function decide(step, decision) {
    if (decision === "reject" && !(await ask({ title: `${step.title} verwerfen?`, text: "Das Ergebnis wird als abgelehnt markiert und nicht in die Kartenmappe gelegt. Du kannst den Schritt neu erzeugen.", confirm: "Verwerfen", danger: true }))) return;
    busy = step.id;
    try {
      s = await post("/api/character/editor/decide", { key: cardKey, step: step.id, decision });
      if (decision === "approve") {
        toast(`${step.title} freigegeben und in die Kartenmappe gelegt.`);
        loadCards().catch(() => {});
      }
    } catch (e) {
      fail(e);
    }
    busy = "";
  }
  const STATUS = {
    none: null,
    running: { icon: "pending", tone: "", label: "läuft oder wartet" },
    review: { icon: "alert", tone: "warn", label: "wartet auf deine Entscheidung" },
    approved: { icon: "check", tone: "ok", label: "freigegeben" },
    rejected: { icon: "x", tone: "", label: "verworfen" },
    failed: { icon: "alert", tone: "bad", label: "fehlgeschlagen" },
    cancelled: { icon: "minus", tone: "", label: "abgebrochen" },
  };
</script>

{#if error}
  <Note tone="bad">{error}</Note>
{:else if !s}
  <p class="muted">Wird geladen …</p>
{:else}
  <section class="stack">
    <div class="row between">
      <h2>{s.card.title}</h2>
      <a class="btn quiet" href="#/charakter">Zurück zur Auswahl</a>
    </div>
    {#if !s.allowed}<Note tone="warn">{s.reason}</Note>{/if}
    {#if s.card.origin === "real_photo"}
      <Note>Diese Karte gilt als Foto einer realen Person: Das Paket entsteht nur jugendfrei, und nur mit Personen, die zugestimmt haben.</Note>
    {/if}

    <div class="stack">
      <h3>1. Foto der Figur</h3>
      <p class="muted small">Ein Ganzkörperfoto, klar sichtbar, einfacher Hintergrund, Hände unten. Das Foto bleibt unverändert.</p>
      <div class="photos" role="radiogroup" aria-label="Foto der Figur">
        {#each s.images as img (img)}
          <label class="photo" class:on={photo === img}>
            <input type="radio" name="photo" value={img} bind:group={photo} />
            <img src={cardImage(cardKey, img)} alt={img} loading="lazy" />
          </label>
        {/each}
      </div>
    </div>

    {#each s.steps as step, i (step.id)}
      {@const mark = STATUS[step.status]}
      <div class="step stack" class:locked={!step.available}>
        <div class="row">
          <h3>{i + 2}. {step.title}</h3>
          {#if mark}<Mark {...mark} />{/if}
          <span class="muted small">ca. {step.minutes} Minuten</span>
        </div>
        <p class="muted small">{step.text}</p>
        {#if !step.available}
          <p class="muted">Zuerst den Charakterbogen erzeugen und freigeben.</p>
        {:else}
          {#if step.id === "sheet"}
            <label class="field"><span>Hintergrund</span><input class="input" maxlength="200" bind:value={background} /></label>
            <label class="field"><span>Was das Foto nicht zeigt (optional, Englisch, z. B. "a scar over the left eyebrow")</span><input class="input" maxlength="200" bind:value={details} /></label>
          {:else if step.id === "closeups"}
            <label class="field"><span>Hintergrund</span><input class="input" maxlength="200" bind:value={background} /></label>
          {:else}
            <div class="form-grid">
              {#each expressions as _, k}
                <label class="field"><span>Ausdruck {k + 1}</span><input class="input" maxlength="200" bind:value={expressions[k]} /></label>
              {/each}
            </div>
            <p class="muted small">Trägt die Figur eine Brille, schreibe dazu z. B. "keeps the sunglasses on". Bei starken Ausdrücken lässt das Modell sie sonst manchmal weg.</p>
          {/if}
          <div class="row">
            <button type="button" class="btn primary" disabled={!s.allowed || !photo || step.status === "running" || busy === step.id} onclick={() => start(step)}>
              <Icon name="play" size={16} />{step.status === "none" ? "Erzeugen" : "Neu erzeugen"}
            </button>
            {#if step.status === "running"}<a href="#/warteschlange">Warteschlange ansehen</a>{/if}
          </div>
          {#if running(step)}
            <p class="muted small">{phaseLabel(store.job.phase)}{store.job.max_steps ? `, Schritt ${store.job.step} von ${store.job.max_steps}` : ""}, {duration(store.job.elapsed)}</p>
          {/if}
          {#if step.error}<Note tone="bad">{step.error}</Note>{/if}
          {#if step.status === "review" && step.result}
            <button type="button" class="preview" aria-label="Ergebnis groß ansehen" onclick={() => openOverlay({ ergebnis: step.result })}>
              <img src={resultImage(step.result)} alt="Ergebnis {step.title}" />
            </button>
            <div class="row">
              <button type="button" class="btn primary" disabled={busy === step.id} onclick={() => decide(step, "approve")}><Icon name="check" size={16} />Freigeben, in die Kartenmappe legen</button>
              <button type="button" class="btn" disabled={busy === step.id} onclick={() => decide(step, "reject")}><Icon name="x" size={16} />Verwerfen</button>
            </div>
          {/if}
          {#if step.status === "approved" && step.approved}
            <button type="button" class="preview" aria-label="Freigegebenes Bild ansehen" onclick={() => openOverlay({ karte: cardKey, bild: step.approved })}>
              <img src={cardImage(cardKey, step.approved)} alt="Freigegeben: {step.title}" />
            </button>
            <p class="muted small">In der Kartenmappe als <span class="mono">{step.approved}</span> (Gruppe „Referenzpaket“).</p>
          {/if}
        {/if}
      </div>
    {/each}
  </section>
{/if}

<style>
  .between { justify-content: space-between; }
  .photos { display: flex; gap: 10px; flex-wrap: wrap; }
  .photo { position: relative; width: 96px; height: 128px; border: 2px solid var(--line); border-radius: var(--r); overflow: hidden; cursor: pointer; background: var(--mat); }
  .photo.on { border-color: var(--select); }
  .photo input { position: absolute; opacity: 0; inset: 0; }
  .photo img { width: 100%; height: 100%; object-fit: cover; }
  .step { padding: 14px 0; border-top: 1px solid var(--line); }
  .step.locked { opacity: 0.6; }
  .preview { display: block; width: fit-content; max-width: 100%; padding: 0; border: 1px solid var(--line); border-radius: var(--r); background: var(--mat); cursor: zoom-in; overflow: hidden; }
  .preview img { display: block; max-width: 100%; max-height: 420px; object-fit: contain; }
</style>
