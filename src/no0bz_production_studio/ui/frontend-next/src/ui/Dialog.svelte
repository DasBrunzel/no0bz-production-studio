<script>
  // Fenster ueber der Seite (native <dialog>: Fokusfalle und Esc kommen vom Browser).
  import Toasts from "./Toasts.svelte";
  let { label, wide = false, onclose, children } = $props();
  let el;
  let pressedOutside = false;
  $effect(() => {
    el.showModal();
    return () => el.open && el.close();
  });
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<dialog
  bind:this={el}
  aria-label={label}
  class="m-auto max-h-[calc(100dvh-24px)] animate-[pop_180ms_var(--ease-out-soft)] overflow-auto overscroll-contain rounded-2xl border border-line-strong bg-raised p-0 text-fg shadow-glow backdrop:bg-scrim backdrop:backdrop-blur-sm max-sm:h-dvh max-sm:max-h-none max-sm:w-screen max-sm:max-w-none max-sm:rounded-none max-sm:border-0 {wide ? 'w-[min(1080px,calc(100vw-32px))]' : 'w-[min(520px,calc(100vw-32px))]'}"
  oncancel={(e) => { e.preventDefault(); onclose(); }}
  onpointerdown={(e) => (pressedOutside = e.target === el)}
  onclick={(e) => { if (pressedOutside && e.target === el) onclose(); }}
>
  <div class="p-5 sm:p-6">{@render children()}</div>
  <Toasts />
</dialog>
