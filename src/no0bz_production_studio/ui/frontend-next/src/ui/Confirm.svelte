<script>
  // Rueckfrage zu ask() aus lib/ui.svelte.js (gleiche Schnittstelle wie bisher: title, text, confirm, cancel, danger, input).
  import { onMount } from "svelte";
  import Button from "./Button.svelte";
  let { ask } = $props();
  let dlg;
  // Die Rueckfrage wird mit {#key} je Frage neu aufgebaut, der Startwert gilt also nur einmal.
  // svelte-ignore state_referenced_locally
  let value = $state(ask.input?.value ?? "");
  onMount(() => dlg.showModal());
  const done = (v) => ask.resolve(v);
</script>

<dialog
  bind:this={dlg}
  class="m-auto w-[min(440px,calc(100vw-32px))] animate-[pop_180ms_var(--ease-out-soft)] rounded-2xl border border-line-strong bg-raised p-0 text-fg shadow-glow backdrop:bg-scrim backdrop:backdrop-blur-sm"
  oncancel={(e) => { e.preventDefault(); done(null); }}
  onclick={(e) => e.target === dlg && done(null)}
>
  <form class="flex flex-col gap-4 p-6" onsubmit={(e) => { e.preventDefault(); done(ask.input ? value : true); }}>
    <h2 class="text-lg font-semibold tracking-tight">{ask.title}</h2>
    {#if ask.text}<p class="text-muted">{ask.text}</p>{/if}
    {#if ask.input}
      <label class="flex flex-col gap-1.5">
        <span class="text-[13px] text-muted">{ask.input.label}</span>
        <!-- svelte-ignore a11y_autofocus -->
        <input class="h-10 rounded-xl border border-line-strong bg-bg px-3" bind:value autofocus />
        {#if ask.input.hint}<span class="text-xs text-muted">{ask.input.hint}</span>{/if}
      </label>
    {/if}
    <div class="flex justify-end gap-2">
      <Button variant="ghost" onclick={() => done(null)}>{ask.cancel || "Abbrechen"}</Button>
      <Button type="submit" variant={ask.danger ? "danger" : "primary"}>{ask.confirm || "OK"}</Button>
    </div>
  </form>
</dialog>
