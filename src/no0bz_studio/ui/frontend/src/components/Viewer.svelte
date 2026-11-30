<script>
  // Geruest der Bildansichten: Buehne links, Angaben rechts, optional feste Leiste unten rechts.
  import Dialog from "./Dialog.svelte";
  import Icon from "./Icon.svelte";
  let { label, title, onclose, onkeydown, stage, children, footer } = $props();
</script>

<Dialog kind="full" {label} {onclose} {onkeydown}>
  <div class="viewer">
    {@render stage()}
    <div class="side">
      <header>
        <h1 title={title}>{title}</h1>
        <button type="button" class="btn quiet icon" aria-label="Schließen" onclick={onclose}><Icon name="x" /></button>
      </header>
      <div class="scroll">{@render children()}</div>
      {#if footer}<footer>{@render footer()}</footer>{/if}
    </div>
  </div>
</Dialog>

<style>
  .viewer { display: grid; grid-template-columns: minmax(0, 1fr) minmax(360px, 440px); height: 100%; }
  .side { display: flex; flex-direction: column; min-height: 0; background: var(--surface); border-left: 1px solid var(--line); }
  header { display: flex; align-items: flex-start; gap: 12px; padding: 16px 14px 12px 22px; }
  h1 { flex: 1; min-width: 0; padding-top: 6px; font-size: 18px; overflow-wrap: anywhere; }
  .scroll { flex: 1; min-height: 0; overflow-y: auto; padding: 0 22px 24px; }
  .scroll :global(section) { padding: 18px 0; border-top: 1px solid var(--line); display: flex; flex-direction: column; gap: 12px; }
  .scroll :global(section:first-child) { border-top: 0; padding-top: 0; }
  footer { padding: 14px 22px; border-top: 1px solid var(--line); background: var(--surface); }
  @media (max-width: 760px) {
    .viewer { display: block; height: auto; }
    .side { border-left: 0; display: block; }
    header { position: sticky; top: 0; z-index: 2; background: var(--surface); padding: 10px 8px 10px 16px; }
    .scroll { overflow: visible; padding: 4px 16px 24px; }
    footer { position: sticky; bottom: 0; padding: 12px 16px; }
  }
</style>
