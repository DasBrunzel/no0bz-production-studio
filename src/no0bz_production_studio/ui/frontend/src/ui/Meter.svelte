<script>
  // value: 0..1, null = laeuft ohne bekannte Dauer
  let { value = null, label = "", tone = "accent", class: extra = "" } = $props();
  const fill = { accent: "bg-accent", ok: "bg-ok", warn: "bg-warn", bad: "bg-bad" };
  const pct = $derived(value == null ? null : Math.round(Math.min(1, Math.max(0, value)) * 100));
</script>

<div
  class="relative h-1.5 overflow-hidden rounded-full bg-line {extra}"
  role="progressbar"
  aria-label={label || "Fortschritt"}
  aria-valuemin="0"
  aria-valuemax="100"
  aria-valuenow={pct ?? undefined}
>
  {#if pct == null}
    <i class="absolute inset-y-0 left-0 w-2/5 rounded-full {fill[tone]} animate-[slide_1.4s_ease-in-out_infinite_alternate]"></i>
  {:else}
    <i class="block h-full rounded-full transition-[width] duration-500 ease-linear {fill[tone]}" style:width="{pct}%"></i>
  {/if}
</div>
