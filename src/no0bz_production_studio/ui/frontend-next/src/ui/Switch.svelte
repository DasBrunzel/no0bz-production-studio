<script>
  // Schalter mit Beschriftung. checked zeigt immer den uebergebenen Stand; onchange meldet den Wunsch.
  let { checked = false, label, disabled = false, onchange } = $props();
</script>

<label class="inline-flex min-h-9 w-fit cursor-pointer items-center gap-3 font-medium {disabled ? 'opacity-50' : ''}">
  <input type="checkbox" role="switch" {checked} {disabled} onchange={onchange} class="peer sr-only" />
  <span class="relative h-6 w-11 rounded-full border border-line-strong bg-bg transition-colors peer-checked:border-accent peer-checked:bg-accent peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-accent after:absolute after:top-[3px] after:left-[3px] after:size-4 after:rounded-full after:bg-muted after:transition-transform after:content-[''] peer-checked:after:translate-x-5 peer-checked:after:bg-on-accent"></span>
  <span>{label}</span>
</label>
