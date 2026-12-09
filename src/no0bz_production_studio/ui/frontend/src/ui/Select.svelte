<script>
  import { control } from "./styles.js";
  let { value = $bindable(), class: extra = "", children, ...rest } = $props();
</script>

<span class="relative block">
  <select bind:value class="{control} cursor-pointer appearance-none pr-9 text-ellipsis {extra}" {...rest}>{@render children()}</select>
  <svg class="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 text-muted" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="m6 9.5 6 6 6-6" /></svg>
</span>
