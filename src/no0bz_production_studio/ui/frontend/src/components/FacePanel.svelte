<script>
  // Gesichter erkennen, Charakteren zuordnen und vergleichen. Nur ein Hinweis, keine Freigabe.
  import { tick } from "svelte";
  import { api, explain, post, qs } from "../lib/api.js";
  import { isModelFolder, num, similarity } from "../lib/labels.js";
  import { store, loadResults } from "../lib/store.svelte.js";
  import { fail, toast, unsaved } from "../lib/ui.svelte.js";
  import { fixes, fixState, openResult } from "../lib/facefix.svelte.js";
  import FaceFixDialog from "../overlays/FaceFixDialog.svelte";
  import Icon from "./Icon.svelte";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let { path, saved, faces = $bindable(), assign = $bindable(), active = $bindable(), onsaved } = $props();
  let busy = $state(""); // "" | "detect" | "compare"
  let error = $state("");
  let list = $state();
  let fixing = $state.raw(null); // { path, index, key, title, result } fuer den Korrektur-Dialog

  const FIX_STATES = {
    queued: { icon: "pending", tone: "warn", label: "wartet in der Warteschlange" },
    running: { icon: "pending", tone: "warn", label: "läuft" },
    done: { icon: "check", tone: "ok", label: "fertig" },
    cancelled: { icon: "minus", tone: "", label: "abgebrochen" },
    error: { icon: "alert", tone: "bad", label: "fehlgeschlagen" },
    unknown: { icon: "minus", tone: "", label: "Stand nicht bekannt" },
  };
  const mine = $derived(fixes.list.filter((f) => f.source === path));

  const results = $derived(saved?.qc_faces || []);
  const shown = $derived(faces?.path === path);
  const people = $derived(store.cards.filter((c) => c.category === "Charakter" && c.n_images > 0 && !isModelFolder(c)));
  const known = $derived(new Set(people.map((c) => c.key)));
  const named = $derived(Object.entries(assign).filter(([, key]) => known.has(key)).map(([i, key]) => ({ index: Number(i), key })));
  const resultFor = (i) => results.find((r) => r.index === i && r.key === assign[i]);

  const compact = (o) => JSON.stringify(Object.entries(o || {}).filter(([, v]) => v).sort());
  $effect(() => {
    unsaved.faces = shown && compact(assign) !== compact(saved?.faces_assigned);
    return () => (unsaved.faces = false);
  });
  $effect(() => {
    path;
    error = "";
    fixing = null;
  });
  // Klick auf einen Rahmen im Bild springt zur passenden Auswahl.
  $effect(() => {
    const i = active;
    if (i >= 0) tick().then(() => {
      const el = list?.querySelector(`[data-face="${i}"] select`);
      if (el && document.activeElement !== el) el.focus();
    });
  });

  async function detect() {
    const p = path;
    busy = "detect";
    store.qcBusy = p;
    error = "";
    try {
      const r = await api("/api/faces/detect?" + qs({ path: p }));
      if (p === path) {
        assign = { ...r.assigned };
        faces = { ...r, path: p };
      }
    } catch (e) {
      if (p === path) error = explain(e);
    }
    store.qcBusy = "";
    busy = "";
  }

  async function compare() {
    const p = path;
    busy = "compare";
    store.qcBusy = p;
    error = "";
    try {
      await post("/api/faces/compare", { path: p, assignments: named });
      toast("Gesichter verglichen und gespeichert.");
      await onsaved(p);
      if (p === path) assign = { ...(saved?.faces_assigned || {}) };
      if (store.resultsLoaded) loadResults().catch(fail);
    } catch (e) {
      if (p === path) error = explain(e);
      else fail(e);
    }
    store.qcBusy = "";
    busy = "";
  }
  function hide() {
    faces = null;
    assign = {};
    active = -1;
  }
</script>

{#snippet detail(r)}
  <div class="row">
    {#if r.similarity_max == null}<Mark icon="minus" label="kein Gesicht in den Kartenbildern" />{:else}<Mark {...similarity(r.similarity_max)} />{/if}
    <span class="muted small">{r.size_px} px</span>
  </div>
  {#if r.hint}<Note tone="warn">{r.hint}</Note>{/if}
  {#if r.per_ref.length}
    <details>
      <summary>Einzelwerte ({r.per_ref.length})</summary>
      <p class="muted small">Es zählt der beste Wert. Mittel: {num(r.similarity_mean, 2)}</p>
      <dl class="facts">{#each r.per_ref as x}<dt class="mono">{x.file}</dt><dd><Mark {...similarity(x.similarity)} /></dd>{/each}</dl>
    </details>
  {/if}
{/snippet}

<section>
  <h2>Gesichter zuordnen</h2>
  {#if error}<Note tone="bad">{error}</Note>{/if}

  {#if !shown}
    <p class="muted">Markiert alle Gesichter im Bild. Du ordnest sie Charakteren zu und vergleichst sie mit den Bildern der Karten.</p>
    <p class="muted small">Braucht das Modell von InsightFace. Fehlt es, richtest du es unter <a href="#/einstellungen">Einstellungen</a> ein.</p>
    {#each results as r (r.index)}
      <div class="face"><b>{r.index + 1}. {r.title}</b>{@render detail(r)}</div>
    {/each}
    <div><button type="button" class="btn" disabled={!!store.qcBusy} onclick={detect}><Icon name="scan" size={16} />{busy === "detect" ? "Sucht Gesichter …" : "Gesichter markieren"}</button></div>
  {:else if !faces.faces.length}
    <p>In diesem Bild wurde kein Gesicht gefunden.</p>
    <div><button type="button" class="btn quiet" onclick={hide}>Schließen</button></div>
  {:else}
    <p class="muted small">Nummeriert von links nach rechts. Wählbar sind Charaktere, deren Karte Bilder hat.</p>
    <div class="stack" bind:this={list}>
      {#each faces.faces as f (f.index)}
        {@const r = resultFor(f.index)}
        <div class="face" class:active={f.index === active} data-face={f.index}>
          <label class="field"><span>Gesicht {f.index + 1}: Wer ist das?</span>
            <select value={assign[f.index] || ""} disabled={busy === "compare"} onfocus={() => (active = f.index)} onchange={(e) => (assign = { ...assign, [f.index]: e.currentTarget.value })}>
              <option value="">Nicht zuordnen</option>
              {#if assign[f.index] && !known.has(assign[f.index])}<option value={assign[f.index]}>Karte fehlt oder hat keine Bilder</option>{/if}
              {#each people as c (c.key)}<option value={c.key}>{c.title}</option>{/each}
            </select>
          </label>
          {#if r}{@render detail(r)}
          {:else if f.size_px < 110}<Note tone="warn">Nur {f.size_px} px groß. Unter 110 px ist der Vergleich unzuverlässig.</Note>{/if}
          <div>
            <button type="button" class="btn" disabled={!known.has(assign[f.index]) || busy === "compare"} title={known.has(assign[f.index]) ? undefined : "Ordne dem Gesicht zuerst einen Charakter zu"}
              onclick={() => (fixing = { path, index: f.index, key: assign[f.index], title: people.find((c) => c.key === assign[f.index]).title, result: r })}>
              <Icon name="face" size={16} />Gesicht korrigieren …
            </button>
          </div>
        </div>
      {/each}
    </div>
    {#if !people.length}<Note>Es gibt noch keine Charakterkarten.</Note>{/if}
    <div class="row">
      <button type="button" class="btn primary" disabled={!named.length || !!store.qcBusy} onclick={compare}>{busy === "compare" ? "Vergleicht …" : "Vergleichen"}</button>
      <button type="button" class="btn quiet" disabled={busy === "compare"} onclick={hide}>Markierungen ausblenden</button>
    </div>
    <p class="muted small">Die Korrektur hilft vor allem bei Gesichtern, die deutlich abweichen (unter etwa 0,45). Passt ein Gesicht schon, bringt sie nichts. Es entsteht immer ein neues Bild.</p>
    <p class="muted small">Zuordnung und Werte werden beim Vergleichen gespeichert. Ab 0,50 passt es, 0,35 bis 0,50 ist unsicher, darunter weicht es ab. Die Entscheidung triffst du.</p>
  {/if}

  {#each mine as f (f.id)}
    {@const state = fixState(f)}
    <div class="face">
      <div class="row"><b>Korrektur Gesicht {f.index + 1}, {f.title}</b><Mark {...FIX_STATES[state] || FIX_STATES.unknown} /></div>
      {#if f.problem}<Note tone={f.problem.tone}>{f.problem.text}</Note>{/if}
      {#if f.hint}<Note tone="warn">{f.hint}</Note>{/if}
      {#if f.error}<Note tone="bad">{f.error}</Note>{/if}
      {#if f.path}<div><button type="button" class="btn primary" onclick={() => openResult(f.path)}>Ergebnis öffnen</button></div>
      {:else if state === "queued" || state === "running"}<p class="muted small">Fortschritt und Abbrechen unter <a href="#/warteschlange">Warteschlange</a></p>{/if}
    </div>
  {/each}
</section>

{#if fixing && fixing.path === path}
  <FaceFixDialog path={fixing.path} index={fixing.index} cardKey={fixing.key} title={fixing.title} result={fixing.result} onclose={() => (fixing = null)} />
{/if}

<style>
  .face { display: flex; flex-direction: column; gap: 8px; padding-left: 12px; border-left: 2px solid var(--line); overflow-wrap: anywhere; }
  .face.active { border-color: var(--select); }
</style>
