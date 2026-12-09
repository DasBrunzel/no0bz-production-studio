<script>
  import Card from "../ui/Card.svelte";
  let { title } = $props();
</script>

<Card class="mx-auto mt-16 flex max-w-lg flex-col gap-4 p-8">
  <h1 class="text-2xl font-semibold tracking-tight">{title}</h1>
  <p class="text-muted">Diese Seite ist nicht verfügbar.</p>
</Card>
