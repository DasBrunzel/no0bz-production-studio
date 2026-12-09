<script>
  import { ui } from "@lib/ui.svelte.js";
  import Button from "./Button.svelte";
  import Dialog from "./Dialog.svelte";
  import Facts from "./Facts.svelte";
  const close = () => (ui.help = false);
  const KEYS = [
    ["←  →", "Vorheriges oder nächstes Bild"],
    ["Leertaste", "Originalgröße ein- und ausschalten"],
    ["Esc", "Ansicht oder Fenster schließen"],
    ["Strg K", "Befehlspalette (Seiten finden)"],
    ["?", "Diese Übersicht"],
  ];
</script>

<Dialog label="Tastenkürzel" onclose={close}>
  <div class="flex flex-col gap-4">
    <h2 class="text-lg font-semibold tracking-tight">Tastenkürzel</h2>
    <Facts class="items-center">{#each KEYS as [k, text]}<dt><kbd class="inline-block min-w-8 rounded-md border border-line-strong bg-bg px-2 py-0.5 text-center text-fg">{k}</kbd></dt><dd>{text}</dd>{/each}</Facts>
    <p class="text-[12.5px] text-muted">Die Pfeiltasten blättern nicht in der Originalgröße, dort verschieben sie den Ausschnitt. In Textfeldern gelten nur die normalen Tasten.</p>
    <p class="text-[12.5px] text-muted">Freigeben und Ablehnen geht nur per Klick, damit nichts aus Versehen entschieden wird.</p>
    <div><Button onclick={close}>Schließen</Button></div>
  </div>
</Dialog>
