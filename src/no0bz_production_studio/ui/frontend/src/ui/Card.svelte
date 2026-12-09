<script>
  // Flaeche mit feiner Kante. interactive: hebt sich beim Ueberfahren leicht an.
  let { interactive = false, class: extra = "", children, ...rest } = $props();
</script>

<div
  class="rounded-2xl border border-line bg-surface/90 shadow-glow {interactive
    ? 'transition-[transform,border-color] duration-200 ease-out-soft hover:-translate-y-0.5 hover:border-line-strong'
    : ''} {extra}"
  {...rest}
>
  {@render children?.()}
</div>
