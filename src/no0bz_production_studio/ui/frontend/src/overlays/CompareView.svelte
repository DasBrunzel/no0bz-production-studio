<script>
  // Zwei Ergebnisse nebeneinander oder uebereinander. Entschieden wird nur per Klick.
  import { api, post, qs, resultImage } from "../lib/api.js";
  import { STATUS, baseName, similarity } from "../lib/labels.js";
  import { closeOverlay, swapOverlay } from "../lib/router.svelte.js";
  import { loadResults } from "../lib/store.svelte.js";
  import { fail, toast } from "../lib/ui.svelte.js";
  import Dialog from "../components/Dialog.svelte";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import Segmented from "../components/Segmented.svelte";

  let { a, b } = $props();
  let mode = $state("side");
  let cut = $state(50);
  let data = $state({}); // Pfad -> Ergebnis
  let errors = $state({});
  let saving = $state("");
  const sides = $derived([{ letter: "A", path: a }, { letter: "B", path: b }]);

  $effect(() => {
    for (const path of [a, b]) {
      api("/api/result?" + qs({ path }))
        .then((r) => (data[path] = r))
        .catch((e) => (errors[path] = e.message));
    }
  });

  async function setStatus(path, status) {
    saving = path;
    try {
      data[path] = await post("/api/review", { path, status }); // ohne „note“ bleibt die Notiz erhalten
      toast(`${baseName(path)}: ${STATUS[status].label}`);
      loadResults().catch(fail);
    } catch (e) {
      fail(e);
    }
    saving = "";
  }

  function drag(e) {
    if (e.type === "pointermove" && !(e.buttons & 1)) return;
    if (e.type === "pointerdown") e.currentTarget.setPointerCapture(e.pointerId);
    const r = e.currentTarget.getBoundingClientRect();
    cut = Math.round(Math.min(100, Math.max(0, (100 * (e.clientX - r.left)) / r.width)));
  }
</script>

<Dialog kind="full" label="Vergleich" onclose={closeOverlay}>
  <div class="compare">
    <header>
      <h1>Vergleich</h1>
      <div class="mode"><Segmented label="Ansicht" hideLabel value={mode} onchange={(v) => (mode = v)} options={[["side", "Nebeneinander"], ["over", "Übereinander"]]} /></div>
      <button type="button" class="btn quiet" onclick={() => swapOverlay({ vergleich: b, mit: a })}><Icon name="compare" size={16} />A und B tauschen</button>
      <button type="button" class="btn quiet icon close" aria-label="Schließen" onclick={closeOverlay}><Icon name="x" /></button>
    </header>

    {#if mode === "side"}
      <div class="pair images">
        {#each sides as s (s.letter)}
          <div class="image"><img src={resultImage(s.path, true)} alt="{s.letter}: {baseName(s.path)}" /><span class="letter">{s.letter}</span></div>
        {/each}
      </div>
    {:else}
      <div class="images over">
        <!-- Ziehen mit Maus oder Finger; per Tastatur ueber den Regler darunter. -->
        <div class="image drag" role="presentation" onpointerdown={drag} onpointermove={drag}>
          <img src={resultImage(b, true)} alt="B: {baseName(b)}" draggable="false" />
          <img src={resultImage(a, true)} alt="A: {baseName(a)}" draggable="false" style:clip-path="inset(0 {100 - cut}% 0 0)" />
          <span class="line" style:left="{cut}%"></span>
          <span class="letter">A</span><span class="letter right">B</span>
        </div>
        <label class="slider"><span>A</span><input type="range" min="0" max="100" aria-label="Trennlinie: Anteil von A" aria-valuetext="{cut} Prozent A" bind:value={cut} /><span>B</span></label>
      </div>
    {/if}

    <div class="pair details">
      {#each sides as s (s.letter)}
        {@const d = data[s.path]}
        <section class="stack">
          {#if errors[s.path]}
            <Note tone="bad">{errors[s.path]}</Note>
          {:else if !d}
            <p class="muted">Wird geladen …</p>
          {:else}
            <div class="title"><h2>{s.letter}: {d.name}</h2><Mark {...STATUS[d.status]} /></div>
            <div class="row">
              <button type="button" class="btn reject" disabled={!!saving} onclick={() => setStatus(s.path, "rejected")}>{s.letter} ablehnen</button>
              <button type="button" class="btn approve" disabled={!!saving} onclick={() => setStatus(s.path, "approved")}>{s.letter} freigeben</button>
              {#if d.status !== "unreviewed"}<button type="button" class="btn quiet" disabled={!!saving} onclick={() => setStatus(s.path, "unreviewed")}>Zurück auf ungeprüft</button>{/if}
            </div>
            <dl class="facts">
              <dt>Engine</dt><dd>{d.engine || "–"}</dd>
              <dt>Workflow</dt><dd class="mono">{d.workflow || "–"}</dd>
              <dt>Seed</dt><dd class="mono">{d.seed ?? "–"}</dd>
              <dt>Format</dt><dd>{d.format || "–"}</dd>
              {#if d.qc_similarity != null}<dt>Gesichtsmetrik</dt><dd><Mark {...similarity(d.qc_similarity)} /></dd>{/if}
              {#if d.meta?.models?.length}<dt>Modelle</dt><dd class="mono">{d.meta.models.join("\n")}</dd>{/if}
            </dl>
            <div class="prose">{d.meta?.prompt || "Kein Prompt gespeichert."}</div>
          {/if}
        </section>
      {/each}
    </div>
  </div>
</Dialog>

<style>
  .compare { display: flex; flex-direction: column; height: 100%; overflow-y: auto; }
  header { position: sticky; top: 0; z-index: 3; display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; padding: 10px 14px 10px 22px; background: var(--surface); border-bottom: 1px solid var(--line); }
  h1 { font-size: 18px; }
  .mode { width: 290px; }
  .close { margin-left: auto; }
  .pair { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 2px; }
  .images { flex: none; height: 66dvh; background: var(--mat); }
  .image { position: relative; min-width: 0; min-height: 0; height: 100%; overflow: hidden; background: var(--mat); }
  .image img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; user-select: none; }
  .over { display: flex; flex-direction: column; }
  .drag { flex: 1; cursor: ew-resize; touch-action: pan-y; }
  .line { position: absolute; top: 0; bottom: 0; width: 2px; margin-left: -1px; background: #fff; box-shadow: 0 0 3px #000; pointer-events: none; }
  .letter { position: absolute; top: 12px; left: 12px; display: grid; place-items: center; width: 28px; height: 28px; border-radius: 50%; background: rgb(13 14 15 / 0.82); color: #fff; font-weight: 680; pointer-events: none; }
  .letter.right { left: auto; right: 12px; }
  .slider { display: flex; align-items: center; gap: 12px; padding: 8px 22px; font-weight: 620; }
  .slider input { flex: 1; min-height: 28px; accent-color: var(--accent); }
  .details { gap: 32px; padding: 20px 22px 32px; }
  .title { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }
  .title h2 { overflow-wrap: anywhere; }
  @media (max-width: 760px) {
    .compare { height: auto; overflow: visible; }
    header { padding: 8px 8px 10px 16px; }
    .close { order: -1; }
    header h1 { order: -2; }
    .mode { width: 100%; margin-right: 8px; }
    .images { height: 48dvh; }
    .details { gap: 16px; padding: 16px; }
    .details .row .btn { flex: 1 1 100%; white-space: normal; }
    .details .facts { grid-template-columns: minmax(0, 1fr); gap: 2px; }
    .details .title { flex-direction: column; }
  }
</style>
