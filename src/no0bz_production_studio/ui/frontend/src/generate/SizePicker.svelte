<script>
  // Seitenverhaeltnis und Aufloesung, inklusive eigener Groesse.
  import { num } from "@lib/labels.js";
  import { megapixels, snap } from "@lib/sizes.js";
  import { store, form, setRatio } from "@lib/store.svelte.js";
  import Field from "../ui/Field.svelte";
  import Select from "../ui/Select.svelte";
  import Input from "../ui/Input.svelte";
  import Note from "../ui/Note.svelte";

  let { problem, fromReference = false, maxEdge = null } = $props();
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

<div class="flex items-stretch gap-3">
  <div class="flex min-w-0 flex-1 flex-col gap-3">
    <Field label="Seitenverhältnis">
      <Select value={form.fmt} onchange={(e) => setRatio(e.currentTarget.value)}>
        {#each store.formats.ratios as r (r.id)}<option value={r.id}>{r.label}</option>{/each}
      </Select>
    </Field>
    <Field label="Auflösung">
      <Select value={form.quality} onchange={(e) => setSize(e.currentTarget.value)}>
        {#each ratio?.sizes ?? [] as s (s.id)}<option value={s.id} disabled={s.expert_only && !store.info.expert}>{s.label}{s.expert_only && !store.info.expert ? " (Experten-Modus)" : ""}</option>{/each}
        {#if limits}<option value="custom">Benutzerdefiniert</option>{/if}
      </Select>
    </Field>
  </div>
  {#if size?.w > 0 && size?.h > 0}
    <div class="flex w-24 flex-none flex-col items-center justify-center gap-2 rounded-xl bg-bg p-2 text-muted tabular-nums" aria-hidden="true">
      <span class="block rounded-[3px] border-[1.5px] border-line-strong bg-accent-soft {size.w >= size.h ? 'w-16' : 'h-14'}" style:aspect-ratio="{size.w} / {size.h}"></span>
      <small class="text-xs">{num(megapixels(size.w, size.h), 2)} MP</small>
    </div>
  {/if}
</div>

{#if form.quality === "custom" && limits}
  <div class="grid grid-cols-2 gap-3">
    <Field label="Breite (px)"><Input type="number" class="font-mono" min={limits.min} max={limits.max} step={limits.step} bind:value={form.width} onchange={() => (form.width = snap(form.width, limits))} /></Field>
    <Field label="Höhe (px)"><Input type="number" class="font-mono" min={limits.min} max={limits.max} step={limits.step} bind:value={form.height} onchange={() => (form.height = snap(form.height, limits))} /></Field>
  </div>
  <p class="text-[12.5px] text-muted">Wird auf Schritte von {limits.step} px gerundet. Das Seitenverhältnis oben gilt dann nicht.</p>
{/if}
{#if problem}<Note tone={problem.tone}>{problem.text}</Note>{/if}
{#if maxEdge && !fromReference}<p class="text-[12.5px] text-muted">Dieser Workflow rechnet höchstens {maxEdge} px je Seite; größere Auflösungen werden im gleichen Seitenverhältnis verkleinert. Die echte Größe zeigt die Prompt-Vorschau.</p>{/if}
{#if fromReference}<p class="text-[12.5px] text-muted">Dieser Workflow übernimmt die Größe der ersten Referenz. Die Auswahl hier hat keine Wirkung.</p>{/if}
