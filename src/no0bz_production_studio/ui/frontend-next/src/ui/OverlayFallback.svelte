<script>
  // Detailansichten (Ergebnis, Karte, Vergleich, Referenz) gibt es in der neuen Oberflaeche noch nicht:
  // Der Link oeffnet genau dieselbe Ansicht in der bisherigen Oberflaeche.
  import { closeOverlay } from "@lib/router.svelte.js";
  import Button from "./Button.svelte";
  import Dialog from "./Dialog.svelte";
  let { hash } = $props();
</script>

<Dialog label="Ansicht noch nicht verfügbar" onclose={closeOverlay}>
  <div class="flex flex-col gap-4">
    <h2 class="text-lg font-semibold tracking-tight">Diese Ansicht gibt es noch nicht</h2>
    <p class="text-muted">Die Detailansicht (Prüfen, Freigeben, Vergleichen) ist in der neuen Oberfläche noch nicht gebaut. In der bisherigen Oberfläche öffnet sie sich unverändert.</p>
    <div class="flex justify-end gap-2">
      <Button variant="ghost" onclick={closeOverlay}>Schließen</Button>
      <Button variant="primary" href="alt/{hash}">In der bisherigen Oberfläche öffnen</Button>
    </div>
  </div>
</Dialog>
