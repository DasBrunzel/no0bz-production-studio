<script>
  // Geruest der Bildansichten: Buehne links, Angaben rechts, optional feste Leiste unten rechts.
  import Icon from "@old/components/Icon.svelte";
  import Button from "./Button.svelte";
  import Dialog from "./Dialog.svelte";
  let { label, title, onclose, onkeydown, stage, children, footer } = $props();
</script>

<Dialog full {label} {onclose} {onkeydown}>
  <div class="grid h-full grid-cols-[minmax(0,1fr)_minmax(380px,460px)] max-md:block max-md:h-auto">
    {@render stage()}
    <div class="flex min-h-0 flex-col border-l border-line bg-surface max-md:block max-md:border-l-0">
      <header class="flex items-start gap-3 py-4 pr-3.5 pl-6 max-md:sticky max-md:top-0 max-md:z-10 max-md:bg-surface/95 max-md:py-2.5 max-md:pr-2 max-md:pl-4 max-md:backdrop-blur">
        <h1 class="min-w-0 flex-1 pt-1.5 text-lg font-semibold tracking-tight [overflow-wrap:anywhere]" {title}>{title}</h1>
        <Button variant="ghost" size="icon" aria-label="Schließen" onclick={onclose}><Icon name="x" /></Button>
      </header>
      <div class="min-h-0 flex-1 overflow-y-auto px-6 pb-6 max-md:overflow-visible max-md:px-4">{@render children()}</div>
      {#if footer}<footer class="border-t border-line bg-surface/95 px-6 py-3.5 backdrop-blur max-md:sticky max-md:bottom-0 max-md:px-4 max-md:py-3">{@render footer()}</footer>{/if}
    </div>
  </div>
</Dialog>
