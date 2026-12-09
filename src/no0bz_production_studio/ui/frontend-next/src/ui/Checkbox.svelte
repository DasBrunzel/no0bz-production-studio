<script>
  // Auswahlkasten mit Beschriftung und optionalem Erklaertext.
  let { checked = $bindable(false), label, hint = "", disabled = false, class: extra = "", ...rest } = $props();
</script>

<label class="flex cursor-pointer items-start gap-3 rounded-xl py-1.5 {disabled ? 'opacity-50' : ''} {extra}">
  <input type="checkbox" bind:checked {disabled} class="mt-0.5 size-[18px] flex-none cursor-pointer accent-accent" {...rest} />
  <span class="min-w-0"><span class="[overflow-wrap:anywhere]">{label}</span>{#if hint}<small class="block text-[12.5px] leading-snug text-muted">{hint}</small>{/if}</span>
</label>
