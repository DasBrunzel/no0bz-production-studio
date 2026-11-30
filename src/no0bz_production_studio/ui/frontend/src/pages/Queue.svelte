<script>
  import { onMount } from "svelte";
  import { SvelteSet } from "svelte/reactivity";
  import { duration } from "../lib/labels.js";
  import { store, galleryFilter, queueAction, setQueueOpen } from "../lib/store.svelte.js";
  import { ask, toast } from "../lib/ui.svelte.js";
  import Icon from "../components/Icon.svelte";
  import JobPanel from "../components/JobPanel.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";

  const STATES = {
    done: { icon: "check", tone: "ok", label: "fertig" },
    error: { icon: "alert", tone: "bad", label: "fehlgeschlagen" },
    cancelled: { icon: "minus", tone: "", label: "abgebrochen" },
  };
  const q = $derived(store.queue);
  const history = $derived([...q.history].reverse()); // neueste zuerst
  const running = $derived(store.job.state === "running");
  const marked = new SvelteSet();
  // Markierungen verschwundener Auftraege (gestartet, entfernt) fallen weg
  $effect(() => {
    const ids = new Set(q.queued.map((j) => j.id));
    for (const id of [...marked]) if (!ids.has(id)) marked.delete(id);
  });
  function toggleAll() {
    if (marked.size === q.queued.length) marked.clear();
    else for (const j of q.queued) marked.add(j.id);
  }
  async function removeMarked() {
    const ids = [...marked];
    const ok = await ask({
      title: ids.length === 1 ? "Markierten Auftrag entfernen?" : `${ids.length} markierte Aufträge entfernen?`,
      text: "Die Aufträge werden nicht ausgeführt, ihre Einstellungen gehen verloren. Der laufende Auftrag läuft weiter.",
      confirm: "Entfernen",
      danger: true,
    });
    if (ok && (await queueAction("remove-many", { ids }))) {
      marked.clear();
      toast("Markierte Aufträge entfernt.");
    }
  }
  async function cancelAll() {
    const ok = await ask({
      title: "Alle Aufträge abbrechen?",
      text: `Alle ${q.queued.length} wartenden Aufträge werden entfernt${running ? " und der laufende Auftrag wird abgebrochen. Fertige Bilder bleiben erhalten" : ""}. Das lässt sich nicht rückgängig machen.`,
      confirm: "Alle abbrechen",
      cancel: "Nichts abbrechen",
      danger: true,
    });
    if (ok && (await queueAction("cancel-all"))) {
      marked.clear();
      toast("Alle Aufträge abgebrochen.");
    }
  }

  onMount(() => {
    setQueueOpen(true);
    return () => setQueueOpen(false);
  });

  const images = (n) => `${n} ${n === 1 ? "Bild" : "Bilder"}`;
  function details(s) {
    const engine = store.info.engines[s.engine]?.replace(/ \(.*/, "") || s.engine;
    return [images(s.count), s.format, s.refs != null && `${s.refs} ${s.refs === 1 ? "Referenz" : "Referenzen"}`, engine, s.project && `Projekt ${s.project}`]
      .filter(Boolean).join(", ");
  }

  async function togglePause() {
    const paused = !q.paused;
    if (await queueAction("pause", { paused })) toast(paused ? "Warteschlange pausiert." : "Warteschlange läuft weiter.");
  }
  async function remove(job) {
    const ok = await ask({
      title: `„${job.summary.name}“ entfernen?`,
      text: "Der Auftrag wird nicht ausgeführt. Seine Einstellungen gehen verloren.",
      confirm: "Entfernen",
      danger: true,
    });
    if (ok && (await queueAction("remove", { id: job.id }))) toast("Auftrag entfernt.");
  }
  async function clear() {
    const ok = await ask({
      title: "Warteschlange leeren?",
      text: "Alle wartenden Aufträge werden entfernt, ihre Einstellungen gehen verloren. Der laufende Auftrag läuft weiter.",
      confirm: "Alle entfernen",
      danger: true,
    });
    if (ok && (await queueAction("clear"))) toast("Warteschlange geleert.");
  }
  const move = (job, position) => queueAction("move", { id: job.id, position });
  function showResults(s) {
    Object.assign(galleryFilter, { status: "", engine: "", project: s.project || "" });
  }
</script>

<header class="toolbar">
  <h1>Warteschlange</h1>
  <span class="count">{q.queued.length} von {q.max} Plätzen belegt</span>
  <button type="button" class="btn" class:primary={q.paused} disabled={store.queueBusy} onclick={togglePause}>
    <Icon name={q.paused ? "play" : "pause"} size={16} />{q.paused ? "Fortsetzen" : "Pausieren"}
  </button>
  <button type="button" class="btn" disabled={store.queueBusy || !q.queued.length} onclick={clear}><Icon name="trash" size={16} />Leeren</button>
  <button type="button" class="btn" disabled={store.queueBusy || (!q.queued.length && !running)} onclick={cancelAll}><Icon name="stop" size={16} />Alle abbrechen</button>
</header>

<div class="page">
  {#if q.paused}
    <Note tone="warn">
      {running ? "Pausiert: Der laufende Auftrag läuft zu Ende, danach startet kein weiterer." : "Pausiert: Es startet kein Auftrag, bis du fortsetzt."}
    </Note>
  {/if}
  {#if !store.info.comfy.ok && q.queued.length}
    <Note tone="warn">ComfyUI ist nicht erreichbar. Startet jetzt ein Auftrag, schlägt er fehl und der nächste folgt. <a href="#/system">ComfyUI starten</a></Note>
  {/if}

  {#if running}<JobPanel flush />{/if}

  <section class="stack">
    <div class="row"><h2>Als Nächstes</h2>
      {#if q.queued.length}
        <button type="button" class="btn quiet" onclick={toggleAll}>{marked.size === q.queued.length ? "Auswahl aufheben" : "Alle markieren"}</button>
        <button type="button" class="btn" disabled={!marked.size || store.queueBusy} onclick={removeMarked}><Icon name="x" size={16} />{marked.size ? `${marked.size} markierte entfernen` : "Markierte entfernen"}</button>
      {/if}
    </div>
    {#if q.queued.length}
      <ol>
        {#each q.queued as job, i (job.id)}
          <li>
            <input type="checkbox" class="mark" aria-label="{job.summary.name} markieren" checked={marked.has(job.id)} onchange={(e) => (e.currentTarget.checked ? marked.add(job.id) : marked.delete(job.id))} />
            <span class="pos">{i + 1}</span>
            <div class="what">
              <b>{job.summary.name}</b>
              <p class="scene" title={job.summary.scene}>{job.summary.scene}</p>
              <p class="muted small">{details(job.summary)} <span class="mono">{job.summary.workflow}</span></p>
              {#if job.summary.items}<p class="muted small">Testauftrag zählt als ein Auftrag. Reihenfolge nach Modell: <span class="mono">{job.summary.items.join(", ")}</span></p>{/if}
            </div>
            <div class="buttons">
              <button type="button" class="btn quiet icon" aria-label="{job.summary.name} als Nächstes" title="Als Nächstes" disabled={i === 0 || store.queueBusy} onclick={() => move(job, 1)}><Icon name="first" size={16} /></button>
              <button type="button" class="btn quiet icon" aria-label="{job.summary.name} nach oben" title="Nach oben" disabled={i === 0 || store.queueBusy} onclick={() => move(job, i)}><Icon name="up" size={16} /></button>
              <button type="button" class="btn quiet icon" aria-label="{job.summary.name} nach unten" title="Nach unten" disabled={i === q.queued.length - 1 || store.queueBusy} onclick={() => move(job, i + 2)}><Icon name="down" size={16} /></button>
              <button type="button" class="btn quiet icon" aria-label="{job.summary.name} entfernen" title="Entfernen" disabled={store.queueBusy} onclick={() => remove(job)}><Icon name="x" size={16} /></button>
            </div>
          </li>
        {/each}
      </ol>
    {:else}
      <p class="muted">Kein Auftrag wartet. Unter <a href="#/erzeugen">Erzeugen</a> legst du neue an.</p>
    {/if}
  </section>

  <section class="stack">
    <h2>Verlauf</h2>
    {#if history.length}
      <ul>
        {#each history as job (job.id)}
          <li>
            <div class="what">
              <div class="row"><b>{job.summary.name}</b><Mark {...STATES[job.state] || { icon: "pending", label: job.state }} /></div>
              <p class="scene" title={job.summary.scene}>{job.summary.scene}</p>
              <p class="muted small">{job.n_results} von {images(job.summary.count)} erzeugt, {duration(job.elapsed)} <span class="mono">{job.summary.workflow}</span></p>
              {#if job.error}<Note tone="bad">{job.error}</Note>{/if}
              {#if job.item_log?.length}
                <ul class="items">{#each job.item_log as it}<li><span class="mono">{it.workflow}</span>: {it.state === "done" ? "fertig" : it.state === "cancelled" ? "abgebrochen" : "Fehler"}, {duration(it.elapsed)}{it.error ? ` (${it.error})` : ""}</li>{/each}</ul>
              {/if}
            </div>
            {#if job.n_results}<a class="btn quiet" href="#/galerie" onclick={() => showResults(job.summary)}>Projekt in der Galerie</a>{/if}
          </li>
        {/each}
      </ul>
      <p class="muted small">Die letzten 30 Aufträge seit dem Start des Studios.</p>
    {:else}
      <p class="muted">Seit dem Start des Studios ist noch kein Auftrag beendet.</p>
    {/if}
  </section>
</div>

<style>
  .page { display: flex; flex-direction: column; gap: 36px; max-width: 1200px; }
  ol, ul { margin: 0; padding: 0; list-style: none; }
  li { display: flex; align-items: center; gap: 18px; padding: 14px 0; border-top: 1px solid var(--line); }
  li:last-child { border-bottom: 1px solid var(--line); }
  .mark { flex: none; width: 18px; height: 18px; }
  .items { margin: 4px 0 0; padding: 0; list-style: none; font-size: 13px; color: var(--muted); }
  .items li { padding: 1px 0; border: 0; display: block; }
  .pos { width: 24px; flex: none; font-size: 18px; font-weight: 620; color: var(--muted); text-align: right; font-variant-numeric: tabular-nums; }
  .what { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px; overflow-wrap: anywhere; }
  .scene { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; line-clamp: 2; overflow: hidden; max-width: 90ch; }
  .buttons { display: flex; flex: none; }
  @media (max-width: 760px) {
    li { flex-wrap: wrap; gap: 8px 12px; }
    .pos { align-self: flex-start; }
    .what { flex-basis: calc(100% - 40px); }
    .buttons { margin-left: auto; }
  }
</style>
