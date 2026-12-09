<script>
  // Laufender oder letzter Auftrag: Fortschritt, entstehendes Bild, fertige Bilder.
  import { resultImage } from "@lib/api.js";
  import { baseName, duration, phaseLabel } from "@lib/labels.js";
  import { openOverlay } from "@lib/router.svelte.js";
  import { store, cancelJob } from "@lib/store.svelte.js";
  import { isFix } from "@lib/facefix.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Badge from "../ui/Badge.svelte";
  import Button from "../ui/Button.svelte";
  import Card from "../ui/Card.svelte";
  import Meter from "../ui/Meter.svelte";
  import Note from "../ui/Note.svelte";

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

<Card class="flex flex-col gap-5 p-5">
  <div class="flex flex-wrap items-center gap-x-3 gap-y-1.5">
    <h2 class="text-[15px] font-semibold">{running ? "Laufender Auftrag" : "Letzter Auftrag"}</h2>
    {#if job.state === "done"}<Badge tone="ok"><Icon name="check" size={12} />fertig nach {duration(job.elapsed)}</Badge>{/if}
    {#if job.state === "cancelled"}<Badge><Icon name="minus" size={12} />abgebrochen nach {duration(job.elapsed)}</Badge>{/if}
    {#if job.state === "error"}<Badge tone="bad"><Icon name="alert" size={12} />fehlgeschlagen nach {duration(job.elapsed)}</Badge>{/if}
    {#if job.summary?.name}<b class="font-semibold">{job.summary.name}</b>{/if}
    {#if job.summary?.workflow}<span class="font-mono text-[12.5px] text-muted">{job.summary.workflow}</span>{/if}
  </div>
  {#if job.error}<Note tone="bad">{job.error}</Note>{/if}

  {#if running}
    <div class="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
      <div class="grid h-[min(52vh,520px)] place-items-center overflow-hidden rounded-2xl bg-mat">
        {#if job.has_preview && job.preview_url}
          <!-- Gleiches Element behalten: Das alte Bild bleibt stehen, bis das neue geladen ist. -->
          <img src="{job.preview_url}&job={job.id}" alt="Zwischenstand von Bild {current}" class="size-full min-h-0 object-contain" />
        {:else}
          <span class="text-muted">{phaseLabel(job.phase)} …</span>
        {/if}
      </div>
      <div class="flex flex-col gap-4 tabular-nums">
        <div>
          <p class="text-lg font-semibold tracking-tight" role="status">{store.cancelling === job.id ? "Wird abgebrochen" : phaseLabel(job.phase)}</p>
          <p class="text-muted">Bild {current} von {count}</p>
          {#if isFix(job.summary?.workflow)}<p class="text-[12.5px] text-muted">{job.summary.scene}. Die Vorschau zeigt nur den Gesichtsausschnitt.</p>{/if}
        </div>
        <Meter value={steps ? steps.now / steps.max : null} label="Fortschritt von Bild {current}" />
        <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-[13.5px]">
          {#if steps}<dt class="text-muted">Schritt</dt><dd>{steps.now} von {steps.max}</dd>{/if}
          <dt class="text-muted">Läuft seit</dt><dd>{duration(job.elapsed)}</dd>
          {#if job.eta_s != null}<dt class="text-muted">Noch etwa</dt><dd>{duration(job.eta_s)}</dd>{/if}
        </dl>
        {#if count > 1}
          <ol class="m-0 grid list-none grid-cols-[repeat(auto-fill,minmax(60px,1fr))] gap-2 p-0" aria-label="{job.results.length} von {count} Bildern fertig">
            {#each slots as r, i (i)}
              <li class="relative grid aspect-square place-items-center overflow-hidden rounded-xl bg-mat text-muted {!r && i === current - 1 ? 'ring-2 ring-accent' : ''}">
                {#if r}
                  <button type="button" class="size-full p-0" aria-label="{baseName(r.path)} prüfen" onclick={() => open(r.path)}><img src={resultImage(r.path)} alt="" class="size-full object-cover" /></button>
                  <span class="pointer-events-none absolute right-1 bottom-1 grid size-[18px] place-items-center rounded-full bg-black/80 text-white"><Icon name="check" size={12} /></span>
                {:else}{i + 1}{/if}
              </li>
            {/each}
          </ol>
        {/if}
        <div>
          <Button disabled={store.cancelling === job.id} onclick={cancelJob}><Icon name="stop" size={16} />{store.cancelling === job.id ? "Wird abgebrochen …" : "Auftrag abbrechen"}</Button>
        </div>
      </div>
    </div>
  {:else if job.results.length}
    <div class="grid items-start gap-3 {job.results.length > 4 ? 'grid-cols-[repeat(auto-fill,minmax(min(260px,100%),1fr))]' : 'grid-cols-[repeat(auto-fit,minmax(min(380px,100%),1fr))]'}">
      {#each job.results as r (r.path)}
        <button type="button" class="group overflow-hidden rounded-2xl border border-line bg-mat p-0 transition-[border-color,transform] duration-200 ease-out-soft hover:-translate-y-0.5 hover:border-accent" aria-label="{baseName(r.path)} prüfen" onclick={() => open(r.path)}>
          <img src={resultImage(r.path, true)} alt="" class="max-h-[80vh] w-full object-contain" />
        </button>
      {/each}
    </div>
    {#each job.results.filter((r) => r.pose_map) as r (r.path)}
      <div class="flex items-center gap-3">
        <button type="button" class="flex-none overflow-hidden rounded-xl bg-mat p-0" aria-label="Pose-Map prüfen" onclick={() => open(r.pose_map)}><img src={resultImage(r.pose_map)} alt="" class="h-24 w-auto" /></button>
        <span class="text-[12.5px] text-muted">Zwischenergebnis: Pose-Map aus dem Foto der Pose-Quelle (als Bild 1 verwendet). Sie liegt ungeprüft in der Galerie und lässt sich dort als Referenz ablegen.</span>
      </div>
    {/each}
    {#each job.results.filter((r) => r.face_fix) as r (r.path)}
      <Note>Gesichtskorrektur (Gesicht {r.face_fix.face_index + 1}, {r.face_fix.title}): die Messwerte stehen im Ergebnis, Klick auf das Bild.</Note>
    {/each}
    <p class="text-[12.5px] text-muted">Klick auf ein Bild, um es zu prüfen. Neue Bilder sind „ungeprüft“, bis du sie freigibst oder ablehnst.</p>
  {/if}
</Card>
