<script>
  import { ui, closeToast } from "@lib/ui.svelte.js";
  import Icon from "@ui/Icon.svelte";
  // owner: Kennung des Fensters, in dem der Bereich steckt (null = Seite).
  let { owner = null } = $props();
  const shown = $derived((ui.dialogs.at(-1) ?? null) === owner);
</script>

{#if shown}
<div class="pointer-events-none fixed bottom-24 left-1/2 z-50 flex w-[min(480px,calc(100vw-32px))] -translate-x-1/2 flex-col gap-2 lg:bottom-6" role="status" aria-live="polite">
  {#each ui.toasts as t (t.id)}
    <div class="pointer-events-auto flex animate-[pop_180ms_var(--ease-out-soft)] items-start gap-3 rounded-2xl border border-line-strong bg-raised/95 py-3 pr-2 pl-4 shadow-glow backdrop-blur">
      <span class="mt-0.5 {t.bad ? 'text-bad' : 'text-ok'}"><Icon name={t.bad ? "alert" : "check"} size={18} /></span>
      <span class="min-w-0 flex-1 [overflow-wrap:anywhere]">
        {t.text}
        {#if t.action}
          <button type="button" class="ml-2 font-semibold text-accent underline" onclick={() => { closeToast(t.id); t.action.run(); }}>{t.action.label}</button>
        {/if}
      </span>
      <button type="button" class="grid size-7 place-items-center rounded-lg text-muted hover:bg-hover hover:text-fg" aria-label="Meldung schließen" onclick={() => closeToast(t.id)}><Icon name="x" size={14} /></button>
    </div>
  {/each}
</div>
{/if}
