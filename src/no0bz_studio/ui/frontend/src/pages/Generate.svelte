<script>
  import { post, refImage, resultImage } from "../lib/api.js";
  import { baseName, kadeOk, roleLabel } from "../lib/labels.js";
  import { openOverlay } from "../lib/router.svelte.js";
  import { store, form, generate, requestBody } from "../lib/store.svelte.js";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import Segmented from "../components/Segmented.svelte";
  import RefPicker from "../overlays/RefPicker.svelte";

  let picking = $state(false);
  let preview = $state.raw(null);
  let previewError = $state("");
  let previewFor = $state("");
  let previewing = $state(false);
  let previewBox = $state();

  const workflows = $derived(store.workflows.filter((w) => w.engine === form.engine));
  const workflow = $derived(workflows.find((w) => w.id === form.workflow));
  const extraVars = $derived(workflow ? Object.keys(workflow.defaults || {}).filter((k) => !workflow.vars.includes(k)) : []);
  const known = $derived(new Map(store.refs.map((r) => [r.id, r])));
  const stale = $derived((preview || previewError) && previewFor !== promptInputs(requestBody()));
  const job = $derived(store.job);
  const running = $derived(job.state === "running");
  const counts = $derived(Array.from({ length: store.info.max_count }, (_, i) => [i + 1, String(i + 1)]));

  /** Nur was Prompt oder Workflow beeinflusst, macht die Vorschau ungültig. */
  function promptInputs({ count, seed, project, name, vars, ...rest }) {
    return JSON.stringify(rest);
  }
  function setWorkflow(id) {
    form.workflow = id;
    const w = store.workflows.find((x) => x.id === id);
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
    previewing = true;
    previewError = "";
    preview = null;
    try {
      preview = await post("/api/preview", body);
    } catch (e) {
      previewError = e.message;
    }
    previewFor = promptInputs(body);
    previewing = false;
    requestAnimationFrame(() => previewBox?.scrollIntoView({ block: "nearest" }));
  }
  function openResult(path) {
    store.sequence = job.results.map((r) => r.path);
    openOverlay({ ergebnis: path });
  }
</script>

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
              {:else if form.kade && !kadeOk(ref)}
                <Note tone="warn">Im Kade-Modus nicht erlaubt.</Note>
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
      <label class="check"><input type="checkbox" bind:checked={form.kade} /><span>Kade-Modus<small>Nur freigegebene Kade-Bilder, keine Ref1/Ref2</small></span></label>
    </section>

    <section class="stack">
      <h2><label for="scene">Szene</label></h2>
      <textarea id="scene" rows="7" bind:value={form.scene} placeholder="Beschreibe die Szene. Englisch funktioniert am besten."></textarea>
      <div class="checks">
        <label class="check"><input type="checkbox" bind:checked={form.single} /><span>Nur referenzierte Personen<small>Keine weiteren Personen im Bild</small></span></label>
        <label class="check"><input type="checkbox" bind:checked={form.realism} /><span>Realismus-Modus<small>Hängt den Anti-Filter-Text an</small></span></label>
        <label class="check"><input type="checkbox" bind:checked={form.raw} /><span>Prompt unverändert<small>Zum Beispiel für Kamera-LoRAs</small></span></label>
      </div>
    </section>

    {#if preview || previewError || previewing}
      <section class="stack" bind:this={previewBox} aria-live="polite">
        <div class="row between">
          <h2>Prompt-Vorschau</h2>
          {#if stale}<Mark icon="alert" tone="warn" label="Eingaben geändert, Vorschau veraltet" />{/if}
        </div>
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
          {#if !stale && preview.n_refs_needed !== form.refs.length}
            <Note tone="warn">Dieser Workflow braucht genau {preview.n_refs_needed} Referenz(en), ausgewählt: {form.refs.length}.</Note>
          {/if}
          {#each preview.warnings as w}<Note tone="warn">{w}</Note>{/each}
          {#each preview.tips as t}<Note>{t}</Note>{/each}
        {/if}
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
        {#each workflows as w (w.id)}<option value={w.id}>{w.id} ({w.refs.max} Ref., {w.mode})</option>{/each}
      </select>
    </label>
    {#if workflow}
      <p class="muted small">{workflow.description}</p>
      {#each workflow.vars as v (v)}
        <label class="field"><span class="mono">{v}</span><input class="input" bind:value={form.vars[v]} /></label>
      {/each}
      {#each extraVars as v (v)}
        <label class="field"><span><span class="mono">{v}</span> (Standard {workflow.defaults[v]})</span><input class="input" bind:value={form.vars[v]} /></label>
      {/each}
    {/if}
    <Segmented label="Format" value={form.fmt} onchange={(v) => (form.fmt = v)}
      options={store.info.formats.map((x) => [x, x, parseInt(x) > parseInt(x.split(":")[1]) ? "landscape" : "portrait"])} />
    <Segmented label="Qualität" value={form.quality} onchange={(v) => (form.quality = v)} options={[["standard", "Standard"], ["hd", "HD"]]} />
    <Segmented label="Anzahl Bilder" value={form.count} onchange={(v) => (form.count = v)} options={counts} />
    <label class="field"><span>Seed (leer = zufällig)</span><input class="input mono" type="number" step="1" min="0" bind:value={form.seed} /></label>
    <div class="form-grid">
      <label class="field"><span>Projekt</span><input class="input" bind:value={form.project} /></label>
      <label class="field"><span>Name</span><input class="input" bind:value={form.name} /></label>
    </div>
    <div class="actions">
      <button type="button" class="btn" disabled={previewing} onclick={showPreview}>Prompt-Vorschau</button>
      <button type="button" class="btn primary" disabled={running || store.starting} onclick={generate}>
        {running ? "Auftrag läuft …" : form.count === 1 ? "1 Bild erzeugen" : `${form.count} Bilder erzeugen`}
      </button>
    </div>
    {#if !store.info.comfy.ok}<Note tone="warn">ComfyUI ist nicht erreichbar. Die Vorschau funktioniert trotzdem.</Note>{/if}
    <p class="muted small">Ein Klick startet genau einen Auftrag. Nichts wird automatisch wiederholt oder freigegeben.</p>
  </aside>
</div>

{#if job.state !== "idle"}
  <section class="job stack">
    <div class="row">
      <h2>{running ? "Laufender Auftrag" : "Letzter Auftrag"}</h2>
      {#if running}
        <Mark icon="pending" tone="warn" label="läuft seit {job.elapsed} s, {job.results.length} von {job.summary?.count} fertig" />
      {:else if job.state === "done"}
        <Mark icon="check" tone="ok" label="fertig nach {job.elapsed} s" />
      {:else}
        <Mark icon="alert" tone="bad" label="fehlgeschlagen nach {job.elapsed} s" />
      {/if}
      {#if job.summary?.workflow}<span class="muted mono">{job.summary.workflow}</span>{/if}
    </div>
    {#if job.error}<Note tone="bad">{job.error}</Note>{/if}
    {#if job.results.length}
      <div class="results">
        {#each job.results as r (r.path)}
          <button type="button" aria-label="{baseName(r.path)} prüfen" onclick={() => openResult(r.path)}><img src={resultImage(r.path, true)} alt="" /></button>
        {/each}
      </div>
      <p class="muted small">Klick auf ein Bild, um es zu prüfen. Neue Bilder sind „ungeprüft“, bis du sie freigibst oder ablehnst.</p>
    {/if}
  </section>
{/if}

{#if picking}<RefPicker onclose={() => (picking = false)} />{/if}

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
  .add { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; min-height: 148px; padding: 16px; border: 1px dashed var(--field); border-radius: var(--r); background: none; cursor: pointer; text-align: center; transition: background var(--ease); }
  .add:hover { background: var(--surface); }
  .checks { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0 16px; }
  .dim { opacity: 0.55; }
  .settings { position: sticky; top: 88px; max-height: calc(100dvh - 104px); overflow-y: auto; gap: 14px; padding: 18px 18px 0; border: 1px solid var(--line); border-radius: 10px; background: var(--surface); }
  .settings > :last-child { padding-bottom: 18px; }
  .actions { position: sticky; bottom: 0; z-index: 2; display: grid; grid-template-columns: auto 1fr; gap: 8px; padding: 12px 0; background: var(--surface); }
  .job { margin-top: 40px; padding-top: 24px; border-top: 1px solid var(--line); }
  .job .row { gap: 6px 14px; }
  .results { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(380px, 100%), 1fr)); gap: 14px; }
  .results button { padding: 0; border: 0; border-radius: var(--r-img); background: var(--mat); cursor: pointer; }
  .results { align-items: start; }
  .results img { width: 100%; max-height: 80vh; object-fit: contain; }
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
