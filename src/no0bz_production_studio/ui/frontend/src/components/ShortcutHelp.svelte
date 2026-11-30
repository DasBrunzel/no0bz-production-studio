<script>
  import { ui } from "../lib/ui.svelte.js";
  import Dialog from "./Dialog.svelte";
  const close = () => (ui.help = false);
  const KEYS = [
    ["←  →", "Vorheriges oder nächstes Bild"],
    ["Leertaste", "Originalgröße ein- und ausschalten"],
    ["Esc", "Ansicht oder Fenster schließen"],
    ["?", "Diese Übersicht"],
  ];
</script>

<Dialog label="Tastenkürzel" onclose={close}>
  <div class="stack">
    <h2>Tastenkürzel</h2>
    <dl class="facts">{#each KEYS as [k, text]}<dt><kbd>{k}</kbd></dt><dd>{text}</dd>{/each}</dl>
    <p class="muted small">Die Pfeiltasten blättern nicht in der Originalgröße, dort verschieben sie den Ausschnitt. In Textfeldern gelten nur die normalen Tasten.</p>
    <p class="muted small">Freigeben und Ablehnen geht nur per Klick, damit nichts aus Versehen entschieden wird.</p>
    <div><button type="button" class="btn" onclick={close}>Schließen</button></div>
  </div>
</Dialog>

<style>
  kbd { display: inline-block; min-width: 30px; padding: 2px 8px; border: 1px solid var(--field); border-radius: 5px; background: var(--bg); color: var(--text); font: inherit; text-align: center; }
</style>
