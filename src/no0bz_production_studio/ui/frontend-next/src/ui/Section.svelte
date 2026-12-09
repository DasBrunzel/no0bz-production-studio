<script>
  // Abschnitt in einer Seitenleiste mit Trennlinie.
  let { title = "", children } = $props();
</script>

<section class="flex flex-col gap-3 border-t border-line py-5 first:border-t-0 first:pt-0">
  {#if title}<h2 class="text-[15px] font-semibold">{title}</h2>{/if}
  {@render children()}
</section>
