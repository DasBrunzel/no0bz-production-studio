<script>
  import { store } from "../../lib/store.svelte.js";
  import Icon from "../../components/Icon.svelte";
  const waiting = $derived(store.queue.queued.length);
</script>

{#if waiting || store.queue.paused}
  <span class="badge" class:paused={store.queue.paused}>
    {#if store.queue.paused}<Icon name="pause" size={11} /><span class="sr">pausiert, </span>{/if}{#if waiting}{waiting}<span class="sr">&nbsp;Aufträge warten</span>{/if}
  </span>
{/if}

<style>
  .badge { position: absolute; left: 15px; top: -7px; display: flex; align-items: center; justify-content: center; gap: 1px; min-width: 18px; height: 18px; padding: 0 5px; border-radius: 9px; background: var(--accent); color: var(--on-accent); font-size: 11px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .badge.paused { padding: 0 4px; }
  .badge :global(svg) { color: inherit !important; }
</style>
