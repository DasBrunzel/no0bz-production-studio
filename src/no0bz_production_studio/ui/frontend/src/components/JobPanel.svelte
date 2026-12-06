<script>
  // Laufender oder letzter Auftrag: Fortschritt, entstehendes Bild, fertige Bilder.
  import { resultImage } from "../lib/api.js";
  import { baseName, duration, phaseLabel } from "../lib/labels.js";
  import { openOverlay } from "../lib/router.svelte.js";
  import { store, cancelJob } from "../lib/store.svelte.js";
  import { isFix } from "../lib/facefix.svelte.js";
  import FixValues from "./FixValues.svelte";
  import Icon from "./Icon.svelte";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let { flush = false } = $props();
  const job = $derived(store.job);
  const running = $derived(job.state === "running");
  const count = $derived(job.summary?.count ?? 1);
  const current = $derived(Math.min(job.index || job.results.length + 1, count));
  const steps = $derived(running && job.max_steps > 0 ? { now: Math.min(job.step || 0, job.max_steps), max: job.max_steps } : null);
  const slots = $derived(Array.from({ length: count }, (_, i) => job.results[i]));

  function open(path) {
    store.sequence = job.results.map((r) => r.path);
    openOverlay({ ergebnis: path });
  }
</script>

<section class="job stack" class:flush>
  <div class="row head">
    <h2>{running ? "Laufender Auftrag" : "Letzter Auftrag"}</h2>
    {#if job.state === "done"}<Mark icon="check" tone="ok" label="fertig nach {duration(job.elapsed)}" />{/if}
    {#if job.state === "cancelled"}<Mark icon="minus" label="abgebrochen nach {duration(job.elapsed)}" />{/if}
    {#if job.state === "error"}<Mark icon="alert" tone="bad" label="fehlgeschlagen nach {duration(job.elapsed)}" />{/if}
    {#if job.summary?.name}<b>{job.summary.name}</b>{/if}
    {#if job.summary?.workflow}<span class="muted mono">{job.summary.workflow}</span>{/if}
  </div>
  {#if job.error}<Note tone="bad">{job.error}</Note>{/if}

  {#if running}
    <div class="live">
      <div class="canvas">
        {#if job.has_preview && job.preview_url}
          <!-- Gleiches Element behalten: Das alte Bild bleibt stehen, bis das neue geladen ist. -->
          <img src="{job.preview_url}&job={job.id}" alt="Zwischenstand von Bild {current}" />
        {:else}
          <span class="muted">{phaseLabel(job.phase)} …</span>
        {/if}
      </div>
      <div class="stack info">
        <div>
          <p class="phase" role="status">{store.cancelling === job.id ? "Wird abgebrochen" : phaseLabel(job.phase)}</p>
          <p class="muted">Bild {current} von {count}</p>
          {#if isFix(job.summary?.workflow)}<p class="muted small">{job.summary.scene}. Die Vorschau zeigt nur den Gesichtsausschnitt.</p>{/if}
        </div>
        <div class="bar" class:open={!steps} role="progressbar" aria-label="Fortschritt von Bild {current}"
          aria-valuemin="0" aria-valuemax={steps?.max ?? 100} aria-valuenow={steps?.now}>
          <span style:width={steps ? `${(100 * steps.now) / steps.max}%` : undefined}></span>
        </div>
        <dl class="facts">
          {#if steps}<dt>Schritt</dt><dd>{steps.now} von {steps.max}</dd>{/if}
          <dt>Läuft seit</dt><dd>{duration(job.elapsed)}</dd>
          {#if job.eta_s != null}<dt>Noch etwa</dt><dd>{duration(job.eta_s)}</dd>{/if}
        </dl>
        {#if count > 1}
          <ol class="slots" aria-label="{job.results.length} von {count} Bildern fertig">
            {#each slots as r, i (i)}
              <li class:now={!r && i === current - 1}>
                {#if r}
                  <button type="button" aria-label="{baseName(r.path)} prüfen" onclick={() => open(r.path)}><img src={resultImage(r.path)} alt="" /></button>
                  <span class="done"><Icon name="check" size={12} /></span>
                {:else}<span class="muted">{i + 1}</span>{/if}
              </li>
            {/each}
          </ol>
        {/if}
        <div>
          <button type="button" class="btn" disabled={store.cancelling === job.id} onclick={cancelJob}>
            <Icon name="stop" size={16} />{store.cancelling === job.id ? "Wird abgebrochen …" : "Auftrag abbrechen"}
          </button>
        </div>
      </div>
    </div>
  {:else if job.results.length}
    <div class="results" class:many={job.results.length > 4}>
      {#each job.results as r (r.path)}
        <button type="button" aria-label="{baseName(r.path)} prüfen" onclick={() => open(r.path)}><img src={resultImage(r.path, true)} alt="" /></button>
      {/each}
    </div>
    {#each job.results.filter((r) => r.pose_map) as r (r.path)}
      <div class="row pose">
        <button type="button" aria-label="Pose-Map prüfen" onclick={() => open(r.pose_map)}><img src={resultImage(r.pose_map)} alt="" /></button>
        <span class="muted small">Zwischenergebnis: Pose-Map aus dem Foto der Pose-Quelle (als Bild 1 verwendet). Sie liegt ungeprüft in der Galerie und lässt sich dort als Referenz ablegen.</span>
      </div>
    {/each}
    {#each job.results.filter((r) => r.face_fix) as r (r.path)}
      <div class="stack fix"><h3>Gesicht {r.face_fix.face_index + 1} nach {r.face_fix.title}</h3><FixValues path={r.path} fix={r.face_fix} warnings={r.warnings} /></div>
    {/each}
    <p class="muted small">Klick auf ein Bild, um es zu prüfen. Neue Bilder sind „ungeprüft“, bis du sie freigibst oder ablehnst.</p>
  {/if}
</section>

<style>
  .fix { max-width: 560px; }
  .pose { align-items: center; gap: 12px; }
  .pose button { flex: none; padding: 0; border: 0; border-radius: var(--r-img); background: var(--mat); cursor: pointer; }
  .pose img { display: block; height: 96px; width: auto; border-radius: var(--r-img); }
  .job { margin-top: 40px; padding-top: 24px; border-top: 1px solid var(--line); }
  .job.flush { margin-top: 0; padding-top: 0; border-top: 0; }
  .head { gap: 6px 14px; }
  .live { display: grid; grid-template-columns: minmax(0, 1fr) minmax(260px, 340px); gap: 28px; align-items: start; }
  .canvas { display: grid; place-items: center; height: min(60vh, 600px); background: var(--mat); border-radius: var(--r-img); overflow: hidden; }
  .flush .canvas { height: min(42vh, 400px); }
  .canvas img { width: 100%; height: 100%; object-fit: contain; min-height: 0; }
  .info { gap: 16px; font-variant-numeric: tabular-nums; }
  .phase { font-size: 18px; font-weight: 620; letter-spacing: -0.01em; }
  .bar { height: 6px; border-radius: 3px; background: var(--line); overflow: hidden; }
  .bar span { display: block; height: 100%; border-radius: inherit; background: var(--accent); transition: width 500ms linear; }
  .bar.open span { width: 35%; animation: run 1.6s ease-in-out infinite alternate; }
  @keyframes run { to { transform: translateX(186%); } }
  .slots { display: grid; grid-template-columns: repeat(auto-fill, minmax(64px, 1fr)); gap: 8px; margin: 0; padding: 0; list-style: none; }
  .slots li { position: relative; display: grid; place-items: center; aspect-ratio: 1; background: var(--mat); border-radius: var(--r-img); overflow: hidden; }
  .slots li.now { box-shadow: inset 0 0 0 2px var(--select); }
  .slots button { width: 100%; height: 100%; padding: 0; border: 0; background: none; cursor: pointer; min-height: 0; }
  .slots button:focus-visible { outline-offset: -2px; }
  .slots img { width: 100%; height: 100%; object-fit: cover; }
  .done { position: absolute; right: 4px; bottom: 4px; display: grid; place-items: center; width: 18px; height: 18px; border-radius: 50%; background: rgb(13 14 15 / 0.82); color: #fff; pointer-events: none; }
  .results { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(380px, 100%), 1fr)); gap: 14px; align-items: start; }
  .results.many { grid-template-columns: repeat(auto-fill, minmax(min(260px, 100%), 1fr)); }
  .results button { padding: 0; border: 0; border-radius: var(--r-img); background: var(--mat); cursor: pointer; }
  .results img { width: 100%; max-height: 80vh; object-fit: contain; }
  @media (max-width: 1000px) {
    .live { grid-template-columns: minmax(0, 1fr); gap: 18px; }
    .canvas { height: min(52vh, 460px); }
  }
</style>
