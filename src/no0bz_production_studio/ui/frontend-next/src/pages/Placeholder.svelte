<script>
  import Button from "../ui/Button.svelte";
  import Card from "../ui/Card.svelte";
  let { title, id } = $props();
</script>

<Card class="mx-auto mt-16 flex max-w-lg flex-col gap-4 p-8">
  <h1 class="text-2xl font-semibold tracking-tight">{title}</h1>
  <p class="text-muted">Diese Seite gibt es in der neuen Oberfläche noch nicht. Sie funktioniert unverändert in der bisherigen Oberfläche und nutzt dieselben Daten.</p>
  <div><Button variant="primary" href="alt/#/{id}">In der bisherigen Oberfläche öffnen</Button></div>
</Card>
