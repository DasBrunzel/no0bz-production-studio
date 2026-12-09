<script>
  // Grosse Bildansicht: eingepasst oder Originalgroesse (1:1).
  import { ui } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "./Button.svelte";
  let { src, alt, zoomed = $bindable(false), onprev, onnext, position = "", overlay, strip } = $props();
  $effect(() => {
    src;
    zoomed = false;
  });
</script>

<div class="flex h-full min-h-0 min-w-0 flex-col bg-mat max-md:h-[62dvh]">
  <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
  <div class="flex min-h-0 flex-1 p-5 pb-2 max-md:p-2 {zoomed ? '!p-0 overflow-auto' : 'overflow-hidden'}" tabindex={zoomed ? 0 : undefined} role={zoomed ? "region" : undefined} aria-label={zoomed ? "Bild in Originalgröße" : undefined}>
    {#key src}
      <div class="grid min-h-0 min-w-0 {zoomed ? 'm-auto flex-none grid-cols-[auto] grid-rows-[auto]' : 'flex-1 grid-cols-[minmax(0,1fr)] grid-rows-[minmax(0,1fr)]'} [&>*]:col-start-1 [&>*]:row-start-1 [&>*]:min-h-0 [&>*]:min-w-0">
        <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
        <img {src} {alt} class="animate-[rise_240ms_var(--ease-out-soft)] {zoomed ? 'h-auto w-auto max-w-none cursor-zoom-out' : 'size-full cursor-zoom-in object-contain'}" onclick={() => (zoomed = !zoomed)} />
        <!-- Liegt deckungsgleich auf dem Bild, eingepasst wie in Originalgroesse. -->
        {#if overlay}<div class="pointer-events-none">{@render overlay()}</div>{/if}
      </div>
    {/key}
  </div>
  {#if strip}{@render strip()}{/if}
  <div class="flex items-center gap-1 px-3 py-2">
    {#if onprev || onnext}
      <Button variant="ghost" size="icon" aria-label="Vorheriges Bild" disabled={!onprev} onclick={onprev}><Icon name="left" /></Button>
      <span class="min-w-16 text-center text-[12.5px] text-muted tabular-nums">{position}</span>
      <Button variant="ghost" size="icon" aria-label="Nächstes Bild" disabled={!onnext} onclick={onnext}><Icon name="right" /></Button>
    {/if}
    <span class="flex-1"></span>
    <Button variant="ghost" size="icon" aria-label="Tastenkürzel anzeigen" title="Tastenkürzel anzeigen" onclick={() => (ui.help = true)}>?</Button>
    <Button variant="ghost" aria-pressed={zoomed} onclick={() => (zoomed = !zoomed)}>{zoomed ? "Einpassen" : "Originalgröße"}</Button>
    <Button variant="ghost" size="icon" href={src} target="_blank" rel="noopener" aria-label="Originaldatei in neuem Tab öffnen" title="Originaldatei in neuem Tab öffnen"><Icon name="external" /></Button>
  </div>
</div>
