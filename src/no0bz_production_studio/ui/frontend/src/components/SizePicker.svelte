<script>
  // Seitenverhaeltnis und Aufloesung, inklusive eigener Groesse.
  import { num } from "../lib/labels.js";
  import { megapixels, snap } from "../lib/sizes.js";
  import { store, form, setRatio } from "../lib/store.svelte.js";
  import Note from "./Note.svelte";

  let { problem, fromReference = false } = $props();
  const ratio = $derived(store.formats.ratios.find((r) => r.id === form.fmt));
  const limits = $derived(store.formats.limits);
  const size = $derived(form.quality === "custom" ? { w: form.width, h: form.height } : ratio?.sizes.find((s) => s.id === form.quality));

  function setSize(id) {
    // Eigene Groesse startet mit den Massen der bisherigen Auswahl.
    if (id === "custom" && size?.w && limits) {
      form.width = snap(size.w, limits);
      form.height = snap(size.h, limits);
    }
    form.quality = id;
  }
</script>

<div class="picker">
  <div class="stack">
    <label class="field"><span>Seitenverhältnis</span>
      <select value={form.fmt} onchange={(e) => setRatio(e.currentTarget.value)}>
        {#each store.formats.ratios as r (r.id)}<option value={r.id}>{r.label}</option>{/each}
      </select>
    </label>
    <label class="field"><span>Auflösung</span>
      <select value={form.quality} onchange={(e) => setSize(e.currentTarget.value)}>
        {#each ratio?.sizes ?? [] as s (s.id)}<option value={s.id} disabled={s.expert_only && !store.info.expert}>{s.label}{s.expert_only && !store.info.expert ? " (Experten-Modus)" : ""}</option>{/each}
        {#if limits}<option value="custom">Benutzerdefiniert</option>{/if}
      </select>
    </label>
  </div>
  {#if size?.w > 0 && size?.h > 0}
    <div class="shape" aria-hidden="true">
      <span class:wide={size.w >= size.h} style:aspect-ratio="{size.w} / {size.h}"></span>
      <small>{num(megapixels(size.w, size.h), 2)} MP</small>
    </div>
  {/if}
</div>

{#if form.quality === "custom" && limits}
  <div class="form-grid">
    <label class="field"><span>Breite (px)</span>
      <input class="input mono" type="number" min={limits.min} max={limits.max} step={limits.step} bind:value={form.width}
        onchange={() => (form.width = snap(form.width, limits))} />
    </label>
    <label class="field"><span>Höhe (px)</span>
      <input class="input mono" type="number" min={limits.min} max={limits.max} step={limits.step} bind:value={form.height}
        onchange={() => (form.height = snap(form.height, limits))} />
    </label>
  </div>
  <p class="muted small">Wird auf Schritte von {limits.step} px gerundet. Das Seitenverhältnis oben gilt dann nicht.</p>
{/if}
{#if problem}<Note tone={problem.tone}>{problem.text}</Note>{/if}
{#if fromReference}<p class="muted small">Dieser Workflow übernimmt die Größe der ersten Referenz. Die Auswahl hier hat keine Wirkung.</p>{/if}

<style>
  .picker { display: flex; gap: 14px; align-items: stretch; }
  .picker .stack { flex: 1; gap: 14px; }
  .shape { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; width: 84px; padding: 8px; border-radius: var(--r); background: var(--bg); color: var(--muted); font-variant-numeric: tabular-nums; }
  .shape span { display: block; height: 56px; max-width: 100%; border: 1.5px solid var(--field); border-radius: 2px; }
  .shape span.wide { height: auto; width: 60px; }
</style>
