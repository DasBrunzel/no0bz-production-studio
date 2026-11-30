<script>
  import { ui, closeToast } from "../lib/ui.svelte.js";
  import Icon from "./Icon.svelte";
</script>

<div class="toasts" role="status" aria-live="polite">
  {#each ui.toasts as t (t.id)}
    <div class="toast" class:bad={t.bad}>
      <span class={t.bad ? "t-bad" : "t-ok"}><Icon name={t.bad ? "alert" : "check"} /></span>
      <span class="text">{t.text}
        {#if t.action}<button type="button" class="action" onclick={() => { closeToast(t.id); t.action.run(); }}>{t.action.label}</button>{/if}
      </span>
      <button type="button" aria-label="Meldung schließen" onclick={() => closeToast(t.id)}><Icon name="x" size={14} /></button>
    </div>
  {/each}
</div>

<style>
  .toasts { position: fixed; z-index: 50; left: 50%; bottom: 24px; transform: translateX(-50%); display: flex; flex-direction: column; gap: 8px; width: min(480px, calc(100vw - 32px)); pointer-events: none; }
  .toast { display: flex; gap: 10px; align-items: flex-start; padding: 10px 8px 10px 14px; border: 1px solid var(--field); border-radius: var(--r); background: var(--raised); pointer-events: auto; }
  .toast > span:first-child { display: flex; padding-top: 1px; }
  .text { flex: 1; overflow-wrap: anywhere; }
  button { display: grid; place-items: center; width: 24px; height: 24px; border: 0; border-radius: 4px; background: none; color: var(--muted); cursor: pointer; }
  button:hover { color: var(--text); }
  .action { display: block; width: auto; height: auto; min-height: 30px; padding: 4px 0; color: var(--select); font-weight: 600; text-decoration: underline; }
  @media (max-width: 760px) { .toasts { bottom: 84px; } }
</style>
