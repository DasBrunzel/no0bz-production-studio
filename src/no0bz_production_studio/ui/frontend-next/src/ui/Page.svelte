<script>
  // Seitenkopf mit Titel (und optionalem Untertitel/Aktionen) und Inhalt in einer Spalte.
  let { title, sub = "", max = "max-w-4xl", actions, children } = $props();
</script>

<div class="mx-auto flex flex-col gap-6 {max}">
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <h1 class="text-3xl font-semibold tracking-tight">{title}</h1>
      {#if sub}<p class="text-muted">{sub}</p>{/if}
    </div>
    {#if actions}<div class="flex flex-wrap gap-2">{@render actions()}</div>{/if}
  </header>
  {@render children()}
</div>
