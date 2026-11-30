<script>
  import Toasts from "./Toasts.svelte";
  // kind: "full" (Bildansicht ueber den ganzen Schirm) oder "box" (Dialogfenster)
  let { label, kind = "box", wide = false, onclose, onkeydown, children } = $props();
  let el;
  let pressedOutside = false;

  $effect(() => {
    el.showModal();
    if (kind === "full") el.focus(); // kein Knopf im Fokus, sonst loest die Leertaste ihn aus
    return () => el.open && el.close();
  });

  // Am Fenster statt am Dialog: Verschwindet der Knopf mit dem Fokus, reagieren die Tasten weiter.
  function key(e) {
    if (e.defaultPrevented || [...document.querySelectorAll("dialog[open]")].at(-1) !== el) return;
    if (e.key === "Escape") {
      e.preventDefault();
      onclose();
      return;
    }
    const t = e.target;
    if (onkeydown && !t.closest("input, textarea, select")) onkeydown(e);
  }
</script>

<svelte:window onkeydown={key} />

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<dialog
  bind:this={el}
  class={kind}
  tabindex="-1"
  class:wide
  aria-label={label}
  oncancel={(e) => {
    if (e.target !== el) return; // „cancel“ kommt auch von Dateifeldern
    e.preventDefault();
    onclose();
  }}
  onpointerdown={(e) => (pressedOutside = e.target === el)}
  onclick={(e) => {
    if (kind === "box" && pressedOutside && e.target === el) onclose();
  }}
>
  <div class="inner">{@render children()}</div>
  <Toasts />
</dialog>

<style>
  dialog { padding: 0; border: 0; color: var(--text); background: var(--surface); max-width: none; max-height: none; overscroll-behavior: contain; }
  dialog::backdrop { background: var(--scrim); }
  .full { width: 100%; height: 100dvh; margin: 0; overflow: hidden; background: var(--bg); }
  dialog:focus { outline: none; }
  .full .inner { height: 100%; }
  .full :global(.toasts) { top: 16px; bottom: auto; left: calc((100% - 420px) / 2); }
  .box { width: min(520px, calc(100vw - 32px)); max-height: calc(100dvh - 48px); margin: auto; border: 1px solid var(--line); border-radius: 10px; overflow: auto; }
  .box.wide { width: min(1080px, calc(100vw - 32px)); }
  .box .inner { padding: 22px 24px; }
  .box[open] { animation: in 140ms ease-out; }
  @keyframes in { from { opacity: 0; } }
  @media (max-width: 760px) {
    .full { overflow-y: auto; }
    .full :global(.toasts) { top: 64px; left: 50%; }
    .full .inner { height: auto; min-height: 100%; }
    .box.wide { width: 100vw; height: 100dvh; max-height: none; border: 0; border-radius: 0; }
    .box .inner { padding: 18px 16px; }
  }
</style>
