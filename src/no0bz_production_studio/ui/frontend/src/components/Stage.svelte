<script>
  // Grosse Bildansicht: eingepasst oder Originalgroesse (1:1).
  import { ui } from "../lib/ui.svelte.js";
  import Icon from "./Icon.svelte";
  let { src, alt, zoomed = $bindable(false), onprev, onnext, position = "", strip, overlay } = $props();
  $effect(() => {
    src;
    zoomed = false;
  });
</script>

<div class="stage">
  <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
  <div class="view" class:zoomed tabindex={zoomed ? 0 : undefined} role={zoomed ? "region" : undefined} aria-label={zoomed ? "Bild in Originalgröße" : undefined}>
    {#key src}
      <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_noninteractive_element_interactions -->
      <div class="canvas">
        <img {src} {alt} onclick={() => (zoomed = !zoomed)} />
        <!-- Liegt deckungsgleich auf dem Bild, eingepasst wie in Originalgroesse. -->
        {#if overlay}<div class="over">{@render overlay()}</div>{/if}
      </div>
    {/key}
  </div>
  {#if strip}{@render strip()}{/if}
  <div class="bar">
    {#if onprev || onnext}
      <button type="button" class="btn quiet icon" aria-label="Vorheriges Bild" disabled={!onprev} onclick={onprev}><Icon name="left" /></button>
      <span class="muted small pos">{position}</span>
      <button type="button" class="btn quiet icon" aria-label="Nächstes Bild" disabled={!onnext} onclick={onnext}><Icon name="right" /></button>
    {/if}
    <span class="gap"></span>
    <button type="button" class="btn quiet icon" aria-label="Tastenkürzel anzeigen" title="Tastenkürzel anzeigen" onclick={() => (ui.help = true)}>?</button>
    <button type="button" class="btn quiet" aria-pressed={zoomed} onclick={() => (zoomed = !zoomed)}>{zoomed ? "Einpassen" : "Originalgröße"}</button>
    <a class="btn quiet icon" href={src} target="_blank" rel="noopener" aria-label="Originaldatei in neuem Tab öffnen" title="Originaldatei in neuem Tab öffnen"><Icon name="external" /></a>
  </div>
</div>

<style>
  .stage { display: flex; flex-direction: column; min-width: 0; min-height: 0; height: 100%; background: var(--mat); }
  .view { flex: 1; min-height: 0; display: flex; overflow: hidden; padding: 20px 20px 8px; }
  .canvas { flex: 1; display: grid; grid-template: minmax(0, 1fr) / minmax(0, 1fr); min-width: 0; min-height: 0; }
  .canvas > * { grid-area: 1 / 1; min-width: 0; min-height: 0; }
  .over { pointer-events: none; }
  .view.zoomed .canvas { flex: none; grid-template: auto / auto; margin: auto; }
  .view img { width: 100%; height: 100%; object-fit: contain; cursor: zoom-in; }
  .view.zoomed { overflow: auto; padding: 0; }
  .view.zoomed img { width: auto; height: auto; max-width: none; cursor: zoom-out; }
  .bar { display: flex; align-items: center; gap: 4px; padding: 6px 12px; }
  .pos { min-width: 64px; text-align: center; font-variant-numeric: tabular-nums; }
  .gap { flex: 1; }
  @media (max-width: 760px) {
    .stage { height: 62dvh; }
    .view { padding: 8px; }
  }
</style>
