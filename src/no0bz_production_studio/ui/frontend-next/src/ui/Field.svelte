<script>
  // Beschriftung ueber einem Feld. Das Feld selbst kommt als Inhalt.
  let { label, hint = "", class: extra = "", children } = $props();
</script>

<label class="flex min-w-0 flex-col gap-1.5 {extra}">
  <span class="text-[13px] text-muted">{label}</span>
  {@render children()}
  {#if hint}<span class="text-xs text-muted">{hint}</span>{/if}
</label>
