<script>
  import { post, refImage } from "../lib/api.js";
  import { roleLabel, usable } from "../lib/labels.js";
  import { tick } from "svelte";
  import { checkSize } from "../lib/sizes.js";
  import { api } from "../lib/api.js";
  import { store, form, generate, requestBody, startsNow } from "../lib/store.svelte.js";
  import JobPanel from "../components/JobPanel.svelte";
  import SizePicker from "../components/SizePicker.svelte";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import Segmented from "../components/Segmented.svelte";
  import SceneTools from "../components/SceneTools.svelte";
  import LoraPicker from "../components/LoraPicker.svelte";
  import RefPicker from "../overlays/RefPicker.svelte";

  let picking = $state(false);
  let pickingPose = $state(false);
  let preview = $state.raw(null);
  let previewError = $state("");
  let previewFor = $state("");
  let previewing = $state(false);
  let previewOpen = $state(true);
  let previewBox = $state();
  let jobBox = $state();
  let previewRun = 0;

  const expert = $derived(!!store.info.expert);
  // Normal nur Workflows der gewaehlten Engine, im Experten-Modus alle (nach Engine gruppiert).
  const groups = $derived(Object.entries(Object.groupBy(store.workflows.filter((w) => expert || w.engine === form.engine), (w) => w.engine)));
  const workflow = $derived(store.workflows.find((w) => w.id === form.workflow));
  const extraVars = $derived(workflow ? Object.keys(workflow.defaults || {}).filter((k) => !workflow.vars.includes(k)) : []);
  const known = $derived(new Map(store.refs.map((r) => [r.id, r])));
  const stale = $derived((preview || previewError) && previewFor !== promptInputs(requestBody()));
  const job = $derived(store.job);
  const running = $derived(job.state === "running");
  const maxCount = $derived(store.info.max_count);
  const locked = $derived(store.workflows.filter((w) => w.engine === form.engine && !usable(w)));
  // „Automatisch“ waehlt nach der Zahl der Referenzen, ohne den VRAM zu pruefen. Gesperrtes hier abfangen.
  const lockedReason = $derived.by(() => {
    const n = form.refs.length;
    const hits = workflow ? [workflow] : store.workflows.filter((w) => w.engine === form.engine && w.mode === "generate" && w.refs.min <= n && n <= w.refs.max);
    return hits.length && !hits.some(usable) ? `${hits[0].id}: ${hits[0].reason || "nicht verfügbar"}` : "";
  });
  const needsPose = $derived(!!workflow?.needs?.includes("pose_map"));
  const poseSource = $derived(needsPose && !form.test ? form.poseSource : null);
  const sizeIgnored = $derived(!!workflow && workflow.size_from !== "format");
  const sizeProblem = $derived(form.quality === "custom" && !sizeIgnored ? checkSize(form.width, form.height, store.formats.limits, expert) : null);
  const blocked = $derived(sizeProblem?.tone === "bad" || !!lockedReason);
  // Testmodus: Modelle, die zur Zahl der Referenzen passen
  let candidates = $state.raw([]);
  let candidateError = $state("");
  $effect(() => {
    if (!form.test) return;
    const n = form.refs.length;
    api("/api/test/candidates?refs=" + n).then((c) => {
      candidates = c;
      candidateError = "";
      const ok = new Set(c.filter((x) => x.usable).map((x) => x.id));
      form.testPick = form.testPick.filter((id) => ok.has(id));
    }).catch((e) => (candidateError = e.message));
  });
  const usableCandidates = $derived(candidates.filter((c) => c.usable));
  const testLabel = $derived(`Testauftrag mit ${form.testPick.length} ${form.testPick.length === 1 ? "Modell" : "Modellen"}`);
  const counts = $derived(Array.from({ length: maxCount }, (_, i) => [i + 1, String(i + 1)]));

  /** Nur was Prompt oder Workflow beeinflusst, macht die Vorschau ungültig. */
  function promptInputs({ count, seed, project, name, vars, ...rest }) {
    return JSON.stringify(rest);
  }
  function setWorkflow(id) {
    form.workflow = id;
    form.loras = [];
    form.poseSource = null;
    const w = store.workflows.find((x) => x.id === id);
    if (w && w.engine in store.info.engines) form.engine = w.engine;
    form.vars = w ? { ...Object.fromEntries(w.vars.map((v) => [v, w.defaults?.[v] ?? ""])), ...w.defaults } : {};
  }
  function setEngine(e) {
    form.engine = e;
    setWorkflow("");
  }
  function move(i, by) {
    const [r] = form.refs.splice(i, 1);
    form.refs.splice(i + by, 0, r);
  }
  async function showPreview() {
    const body = requestBody();
    const run = ++previewRun;
    previewOpen = true;
    previewing = true;
    previewError = "";
    preview = null;
    let result = null;
    let problem = "";
    try {
      result = await post("/api/preview", body);
    } catch (e) {
      problem = e.message;
    }
    if (run !== previewRun) return; // inzwischen geschlossen oder neu angefordert
    preview = result;
    previewError = problem;
    previewFor = promptInputs(body);
    previewing = false;
    requestAnimationFrame(() => previewBox?.scrollIntoView({ block: "nearest" }));
  }
  function closePreview() {
    previewRun++;
    previewing = false;
    preview = null;
    previewError = "";
  }
  const direct = $derived(startsNow());
  const full = $derived(store.queue.queued.length >= store.queue.max);
  /** Beide Knoepfe legen genau einen Auftrag an; nur „Erzeugen“ springt danach zum Fortschritt. */
  async function start() {
    const result = await generate();
    await tick();
    if (result === "running") {
      const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
      jobBox?.scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" });
    }
  }
</script>

{#snippet option(w)}
  <option value={w.id} disabled={!usable(w)}>{w.id} ({w.refs.max} Ref., {w.mode}{w.experimental ? ", experimentell" : ""}{usable(w) ? "" : `, ab ${w.min_vram_gb} GB VRAM`})</option>
{/snippet}

<header class="toolbar"><h1>Erzeugen</h1></header>

<div class="cols">
  <div class="stack main">
    <section class="stack">
      <div class="row between">
        <h2>Referenzen</h2>
        {#if form.refs.length}<span class="muted small">Die Reihenfolge bestimmt Bild 1, 2, …</span>{/if}
      </div>
      <div class="refs">
        {#each form.refs as r, i (r.id)}
          {@const ref = known.get(r.id)}
          <article class="ref">
            <div class="thumb">
              {#if ref}<img src={refImage(r.id)} alt="" />{/if}
              <span class="num">{i + 1}</span>
            </div>
            <div class="stack body">
              <div class="title">
                <b title={r.name}>{r.name}</b>
                <button type="button" class="btn quiet icon" aria-label="{r.name} nach vorn" title="Nach vorn" disabled={i === 0} onclick={() => move(i, -1)}><Icon name="left" size={16} /></button>
                <button type="button" class="btn quiet icon" aria-label="{r.name} nach hinten" title="Nach hinten" disabled={i === form.refs.length - 1} onclick={() => move(i, 1)}><Icon name="right" size={16} /></button>
                <button type="button" class="btn quiet icon" aria-label="{r.name} aus der Szene entfernen" title="Entfernen" onclick={() => form.refs.splice(i, 1)}><Icon name="x" size={16} /></button>
              </div>
              <div class="form-grid">
                <label class="field"><span>Rolle</span>
                  <select bind:value={r.role}>{#each store.info.roles as role}<option value={role}>{roleLabel(role)}</option>{/each}</select>
                </label>
                <label class="field"><span>Name (optional)</span><input class="input" bind:value={r.label} /></label>
              </div>
              {#if !ref}
                <Note tone="bad">Datei nicht mehr vorhanden, vielleicht verschoben. Bitte entfernen und neu auswählen.</Note>
              {/if}
            </div>
          </article>
        {/each}
        <button type="button" class="add" onclick={() => (picking = true)}>
          <Icon name="plus" size={22} />
          <b>{form.refs.length ? "Weitere Referenz" : "Referenz auswählen"}</b>
          {#if !form.refs.length}<span class="muted small">Ohne Referenz entsteht das Bild nur aus dem Text.</span>{/if}
        </button>
      </div>
    </section>

    {#if needsPose && !form.test}
      <section class="stack" aria-labelledby="pose-h">
        <h2 id="pose-h">Pose-Quelle</h2>
        {#if poseSource}
          <article class="ref posebox">
            <div class="thumb"><img src={refImage(poseSource.id)} alt="" /><span class="num">1</span></div>
            <div class="stack body">
              <b title={poseSource.name}>{poseSource.name}</b>
              <p class="muted small">Foto mit einer sichtbaren Person. Das Studio erzeugt daraus beim Start die Pose-Map (Workflow pose.extract.1) und nutzt sie als Bild 1. Die Referenz oben ist Bild 2.</p>
              <div class="row">
                <button type="button" class="btn" onclick={() => (pickingPose = true)}>Anderes Foto</button>
                <button type="button" class="btn quiet" onclick={() => (form.poseSource = null)}>Entfernen</button>
              </div>
            </div>
          </article>
        {:else}
          <button type="button" class="add" onclick={() => (pickingPose = true)}>
            <Icon name="plus" size={22} />
            <b>Foto als Pose-Quelle wählen</b>
            <span class="muted small">Alternativ: fertige Pose-Map als Bild 1 und Person als Bild 2 oben auswählen.</span>
          </button>
        {/if}
      </section>
    {/if}

    <section class="stack">
      <h2><label for="scene">Szene</label></h2>
      <textarea id="scene" rows="7" bind:value={form.scene} placeholder="Beschreibe die Szene. Englisch funktioniert am besten."></textarea>
      <SceneTools />
      <div class="checks">
        <label class="check"><input type="checkbox" bind:checked={form.single} /><span>Nur referenzierte Personen<small>Keine weiteren Personen im Bild</small></span></label>
        <label class="check"><input type="checkbox" bind:checked={form.realism} /><span>Realismus-Modus<small>Hängt den Anti-Filter-Text an</small></span></label>
        <label class="check"><input type="checkbox" bind:checked={form.raw} /><span>Prompt unverändert<small>Zum Beispiel für Kamera-LoRAs</small></span></label>
        <label class="check"><input type="checkbox" bind:checked={form.nsfw} /><span>Erwachsenen-Inhalt (NSFW)<small>Nur mit erfundenen Erwachsenen: Karte mit Alter ab 18 und Herkunft „Erfundene Figur“. Mit Fotos realer Personen und mit Kinder-/Jugend-Karten nie. Auch Stichwörter im Text werden geprüft.</small></span></label>
      </div>
    </section>

    {#if preview || previewError || previewing}
      <section class="stack" bind:this={previewBox} aria-live="polite">
        <div class="row between">
          <h2>Prompt-Vorschau</h2>
          <div class="row">
            {#if stale}<Mark icon="alert" tone="warn" label="Eingaben geändert, Vorschau veraltet" />{/if}
            <button type="button" class="btn quiet" aria-expanded={previewOpen} aria-controls="prompt-preview" onclick={() => (previewOpen = !previewOpen)}>
              <Icon name={previewOpen ? "up" : "down"} size={16} />{previewOpen ? "Einklappen" : "Ausklappen"}
            </button>
            <button type="button" class="btn quiet icon" aria-label="Prompt-Vorschau schließen" title="Schließen" onclick={closePreview}><Icon name="x" size={16} /></button>
          </div>
        </div>
        <div class="stack" id="prompt-preview" hidden={!previewOpen}>
        {#if previewing}
          <p class="muted">Wird erstellt …</p>
        {:else if previewError}
          <Note tone="bad">{previewError}</Note>
        {:else}
          <div class="prose" class:dim={stale}>{preview.prompt}</div>
          <p class="muted small">
            Workflow <span class="mono">{preview.workflow}</span>, {preview.n_refs_needed} Referenz(en),
            {preview.size[0] ? `${preview.size[0]} × ${preview.size[1]} px` : "Größe folgt der ersten Referenz"}
          </p>
          {#if !stale && preview.n_refs_needed !== form.refs.length + (poseSource ? 1 : 0)}
            <Note tone="warn">Dieser Workflow braucht genau {preview.n_refs_needed} Referenz(en), ausgewählt: {form.refs.length + (poseSource ? 1 : 0)}{poseSource ? " (inkl. Pose-Quelle)" : ""}.</Note>
          {/if}
          {#each preview.warnings as w}<Note tone="warn">{w}</Note>{/each}
          {#each preview.tips as t}<Note>{t}</Note>{/each}
        {/if}
        </div>
      </section>
    {/if}
  </div>

  <aside class="stack settings">
    <h2>Einstellungen</h2>
    <label class="field"><span>Engine</span>
      <select value={form.engine} onchange={(e) => setEngine(e.currentTarget.value)}>
        {#each Object.entries(store.info.engines) as [k, v]}<option value={k}>{v}</option>{/each}
      </select>
    </label>
    <label class="field"><span>Workflow</span>
      <select value={form.workflow} onchange={(e) => setWorkflow(e.currentTarget.value)}>
        <option value="">Automatisch (nach Anzahl der Referenzen)</option>
        {#each groups as [engine, list] (engine)}
          {#if expert}
            <optgroup label={engine}>{#each list as w (w.id)}{@render option(w)}{/each}</optgroup>
          {:else}
            {#each list as w (w.id)}{@render option(w)}{/each}
          {/if}
        {/each}
      </select>
    </label>
    {#if lockedReason}<Note tone="bad">{lockedReason}</Note>{/if}
    {#if locked.length}
      <details>
        <summary>{locked.length === 1 ? "1 Workflow gesperrt" : `${locked.length} Workflows gesperrt`}</summary>
        <dl class="facts">{#each locked as w (w.id)}<dt class="mono">{w.id}</dt><dd>{w.reason}</dd>{/each}</dl>
      </details>
    {/if}
    {#if workflow}
      {#if workflow.experimental}<Mark icon="alert" tone="warn" label="Experimentell, noch ungetestet" />{/if}
      <p class="muted small">{workflow.description}</p>
      {#each workflow.vars as v (v)}
        <label class="field"><span class="mono">{v}</span><input class="input" bind:value={form.vars[v]} /></label>
      {/each}
      {#each extraVars as v (v)}
        <label class="field"><span><span class="mono">{v}</span> (Standard {workflow.defaults[v]})</span><input class="input" bind:value={form.vars[v]} /></label>
      {/each}
      {#if workflow.lora_slot}<LoraPicker workflowId={workflow.id} />{/if}
    {/if}
    <label class="check"><input type="checkbox" bind:checked={form.test} /><span>Testmodus: mehrere Modelle<small>Derselbe Auftrag mit allen gewählten Modellen, gleicher Seed, ein Bild je Modell. Zählt als ein Auftrag, mehrere Testaufträge werden nach Modell sortiert.</small></span></label>
    {#if form.test}
      <div class="stack testbox">
        {#if candidateError}<Note tone="bad">{candidateError}</Note>{/if}
        <div class="row">
          <button type="button" class="btn quiet" onclick={() => (form.testPick = usableCandidates.map((c) => c.id))}>Alle verwendbaren</button>
          <button type="button" class="btn quiet" onclick={() => (form.testPick = [])}>Keins</button>
        </div>
        {#each usableCandidates as c (c.id)}
          <label class="check">
            <input type="checkbox" checked={form.testPick.includes(c.id)}
              onchange={(e) => (form.testPick = e.currentTarget.checked ? [...form.testPick, c.id] : form.testPick.filter((x) => x !== c.id))} />
            <span class="mono">{c.id}<small>{c.label}{c.experimental ? ", experimentell" : ""}{c.tested ? "" : ", ungetestet"}</small></span>
          </label>
        {:else}
          <p class="muted small">Zu {form.refs.length} Referenz(en) passt kein verwendbares Modell.</p>
        {/each}
        {#if candidates.length > usableCandidates.length}
          <details><summary class="small">{candidates.length - usableCandidates.length} nicht verwendbar</summary>
            <dl class="facts">{#each candidates.filter((c) => !c.usable) as c (c.id)}<dt class="mono">{c.id}</dt><dd>{c.reason}</dd>{/each}</dl>
          </details>
        {/if}
        {#if form.testPick.length}<p class="muted small">Pro Modell bis zu ca. 5 Minuten. Ergebnisse tauchen einzeln in der Galerie auf; trage Erkenntnisse in docs/knowledge/modelltests.md ein.</p>{/if}
      </div>
    {/if}
    <SizePicker problem={sizeProblem} fromReference={sizeIgnored} />
    {#if maxCount <= 4}
      <Segmented label="Anzahl Bilder" value={form.count} onchange={(v) => (form.count = v)} options={counts} />
    {:else}
      <label class="field"><span>Anzahl Bilder (1 bis {maxCount})</span>
        <input class="input" type="number" min="1" max={maxCount} step="1" value={form.count}
          onchange={(e) => {
            form.count = Math.min(maxCount, Math.max(1, Math.round(Number(e.currentTarget.value) || 1)));
            e.currentTarget.value = form.count;
          }} />
      </label>
    {/if}
    <label class="field"><span>Seed (leer = zufällig)</span><input class="input mono" type="number" step="1" min="0" bind:value={form.seed} /></label>
    <div class="form-grid">
      <label class="field"><span>Projekt</span><input class="input" bind:value={form.project} /></label>
      <label class="field"><span>Name</span><input class="input" bind:value={form.name} /></label>
    </div>
    <div class="actions">
      <button type="button" class="btn" disabled={previewing || sizeProblem?.tone === "bad"} onclick={showPreview}>Prompt-Vorschau</button>
      <button type="button" class="btn" class:primary={!direct} disabled={store.starting || blocked || (!direct && full)} onclick={generate}>In Warteschlange legen</button>
      <button type="button" class="btn main-action" class:primary={direct} disabled={!direct || store.starting || blocked} onclick={start}>
        {running ? "Auftrag läuft …" : !direct ? (store.queue.paused ? "Warteschlange pausiert" : "Aufträge warten") : form.test ? testLabel : form.count === 1 ? "1 Bild erzeugen" : `${form.count} Bilder erzeugen`}
      </button>
    </div>
    {#if store.queue.queued.length || store.queue.paused}
      <Note tone={store.queue.paused || full ? "warn" : ""}>
        {full ? "Die Warteschlange ist voll" : "In der Warteschlange"}: {store.queue.queued.length} von {store.queue.max}.
        {#if store.queue.paused}Sie ist pausiert, neue Aufträge starten erst nach dem Fortsetzen.{/if}
        <a href="#/warteschlange">Ansehen</a>
      </Note>
    {/if}
    {#if !store.info.comfy.ok}<Note tone="warn">ComfyUI ist nicht erreichbar. Du kannst es unter <a href="#/system">System</a> starten. Die Vorschau funktioniert trotzdem.</Note>{/if}
    <p class="muted small">Ein Klick legt genau einen Auftrag an. Läuft und wartet nichts, startet er auch über „In Warteschlange legen“ sofort, außer sie ist pausiert. Deine Eingaben bleiben für den nächsten Auftrag stehen. Nichts wird automatisch wiederholt oder freigegeben.{expert ? " Der Experten-Modus ist an." : ""}</p>
  </aside>
</div>

{#if job.state !== "idle"}<div class="jobbox" bind:this={jobBox}><JobPanel /></div>{/if}

{#if picking}<RefPicker onclose={() => (picking = false)} />{/if}
{#if pickingPose}<RefPicker pose onclose={() => (pickingPose = false)} />{/if}

<style>
  .cols { display: grid; grid-template-columns: minmax(0, 1fr) minmax(320px, 380px); gap: 40px; align-items: start; }
  .main { gap: 32px; }
  .between { justify-content: space-between; }
  .refs { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 14px; }
  .ref { display: flex; flex-direction: column; border: 1px solid var(--line); border-radius: var(--r); background: var(--surface); overflow: hidden; }
  .thumb { position: relative; height: 200px; background: var(--mat); }
  .thumb img { width: 100%; height: 100%; object-fit: contain; }
  .num { position: absolute; top: 8px; left: 8px; display: grid; place-items: center; min-width: 26px; height: 26px; border-radius: 50%; background: rgb(13 14 15 / 0.82); color: #fff; font-weight: 650; }
  .body { padding: 8px 12px 12px; gap: 8px; }
  .title { display: flex; align-items: center; }
  .title b { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .title .btn.icon { width: 32px; min-height: 32px; }
  .posebox { max-width: 360px; }
  .add { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; min-height: 148px; padding: 16px; border: 1px dashed var(--field); border-radius: var(--r); background: none; cursor: pointer; text-align: center; transition: background var(--ease); }
  .add:hover { background: var(--surface); }
  .checks { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0 16px; }
  .dim { opacity: 0.55; }
  .testbox { flex: none; gap: 6px; padding: 8px 10px; border: 1px solid var(--line); border-radius: var(--r); max-height: 260px; overflow-y: auto; }
  .settings { position: sticky; top: 88px; max-height: calc(100dvh - 104px); overflow-y: auto; gap: 14px; padding: 18px 18px 0; border: 1px solid var(--line); border-radius: 10px; background: var(--surface); }
  .settings > :last-child { padding-bottom: 18px; }
  .actions { position: sticky; bottom: 0; z-index: 2; display: grid; grid-template-columns: auto 1fr; gap: 8px; padding: 12px 0; background: var(--surface); }
  .actions .btn { padding-inline: 8px; }
  .main-action { grid-column: 1 / -1; order: -1; }
  .jobbox { scroll-margin-top: 48px; }
  @media (max-width: 1000px) {
    .cols { grid-template-columns: minmax(0, 1fr); gap: 28px; }
    .settings { position: static; max-height: none; overflow: visible; }
  }
  @media (max-width: 760px) {
    .refs { grid-template-columns: minmax(0, 1fr); }
    .settings { padding: 16px 14px 0; }
    .actions { bottom: calc(62px + env(safe-area-inset-bottom)); }
  }
</style>
