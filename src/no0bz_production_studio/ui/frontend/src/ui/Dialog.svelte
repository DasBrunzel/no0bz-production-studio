<script>
  // Fenster ueber der Seite (native <dialog>: Fokusfalle und Esc kommen vom Browser).
  import Toasts from "./Toasts.svelte";
  import { untrack } from "svelte";
  import { ui } from "@lib/ui.svelte.js";
  let { label, wide = false, full = false, onclose, onkeydown, children } = $props();
  let el;
  let pressedOutside = false;
  const id = Symbol("dialog");
  $effect(() => {
    untrack(() => (ui.dialogs = [...ui.dialogs, id]));
    return () => untrack(() => (ui.dialogs = ui.dialogs.filter((d) => d !== id)));
  });
  $effect(() => {
    el.showModal();
    if (full) el.focus(); // kein Knopf im Fokus, sonst loest die Leertaste ihn aus
    return () => el.open && el.close();
  });
  // Am Fenster statt am Dialog: Verschwindet der Knopf mit dem Fokus, reagieren die Tasten weiter.
  function key(e) {
    if (!onkeydown || e.defaultPrevented || [...document.querySelectorAll("dialog[open]")].at(-1) !== el) return;
    if (e.key === "Escape") return; // Esc schliesst ueber das cancel-Ereignis
    if (!e.target.closest?.("input, textarea, select")) onkeydown(e);
  }
</script>

<svelte:window onkeydown={key} />
<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<dialog
  bind:this={el}
  aria-label={label}
  tabindex="-1"
  class="m-auto overscroll-contain bg-raised p-0 text-fg backdrop:bg-scrim backdrop:backdrop-blur-sm focus:outline-none {full
    ? 'h-dvh max-h-none w-screen max-w-none overflow-hidden bg-bg max-md:overflow-y-auto'
    : `max-h-[calc(100dvh-24px)] animate-[pop_180ms_var(--ease-out-soft)] overflow-auto rounded-2xl border border-line-strong shadow-glow max-sm:h-dvh max-sm:max-h-none max-sm:w-screen max-sm:max-w-none max-sm:rounded-none max-sm:border-0 ${wide ? 'w-[min(1080px,calc(100vw-32px))]' : 'w-[min(520px,calc(100vw-32px))]'}`}"
  oncancel={(e) => { e.preventDefault(); onclose(); }}
  onpointerdown={(e) => (pressedOutside = e.target === el)}
  onclick={(e) => { if (pressedOutside && e.target === el) onclose(); }}
>
  <div class={full ? "h-full max-md:h-auto max-md:min-h-full" : "p-5 sm:p-6"}>{@render children()}</div>
  <Toasts owner={id} />
</dialog>
