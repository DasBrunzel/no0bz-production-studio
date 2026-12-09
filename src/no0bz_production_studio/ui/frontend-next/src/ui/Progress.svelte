<script>
  // Fortschrittsbalken; ohne value laeuft er unbestimmt.
  let { value = undefined, max = 1, label = "", class: extra = "" } = $props();
</script>

<progress {max} {value} aria-label={label || undefined} class="block h-2 w-full overflow-hidden rounded-full accent-accent {extra}"></progress>
