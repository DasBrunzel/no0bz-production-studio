<script>
  // Strg+K: Seiten finden und Darstellung wechseln. Bewusst ohne Freigeben/Ablehnen (nur per Klick im Ergebnis).
  import { onMount, tick } from "svelte";
  import { moduleList } from "@lib/modules.svelte.js";
  import { setTheme } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";

  let { onclose } = $props();
  let dlg, input;
  let term = $state("");
  let sel = $state(0);

  const items = $derived([
    ...moduleList().flatMap((m) => m.pages.map((p) => ({ label: p.title, hint: m.title, icon: p.icon, go: `#/${p.id}` }))),
    { label: "Dunkle Darstellung", hint: "Darstellung", icon: "moon", run: () => setTheme("dark") },
    { label: "Helle Darstellung", hint: "Darstellung", icon: "sun", run: () => setTheme("light") },
    { label: "Darstellung folgt dem System", hint: "Darstellung", icon: "screen", run: () => setTheme("system") },
    { label: "Bisherige Oberfläche öffnen", hint: "Wechseln", icon: "external", href: "alt/" },
  ]);
  const shown = $derived(items.filter((i) => `${i.label} ${i.hint}`.toLowerCase().includes(term.trim().toLowerCase())));
  $effect(() => { term; sel = 0; });

  onMount(async () => {
    dlg.showModal();
    await tick();
    input.focus();
  });
  function choose(i) {
    if (!i) return;
    onclose();
    if (i.go) location.hash = i.go;
    else if (i.href) location.href = i.href;
    else i.run?.();
  }
  function key(e) {
    if (e.key === "ArrowDown") { e.preventDefault(); sel = Math.min(sel + 1, shown.length - 1); }
    else if (e.key === "ArrowUp") { e.preventDefault(); sel = Math.max(sel - 1, 0); }
    else if (e.key === "Enter") { e.preventDefault(); choose(shown[sel]); }
  }
  $effect(() => { sel; dlg?.querySelector("[data-sel]")?.scrollIntoView({ block: "nearest" }); });
</script>

<dialog
  bind:this={dlg}
  class="mx-auto mt-[12vh] w-[min(560px,calc(100vw-24px))] animate-[pop_160ms_var(--ease-out-soft)] overflow-hidden rounded-2xl border border-line-strong bg-raised p-0 text-fg shadow-glow backdrop:bg-scrim backdrop:backdrop-blur-sm"
  oncancel={(e) => { e.preventDefault(); onclose(); }}
  onclick={(e) => e.target === dlg && onclose()}
  aria-label="Suchen und Befehle"
>
  <div class="flex items-center gap-3 border-b border-line px-4">
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" class="text-muted" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m20 20-4-4"/></svg>
    <input bind:this={input} bind:value={term} onkeydown={key} class="h-14 flex-1 bg-transparent text-[15px] outline-none placeholder:text-muted" placeholder="Seite oder Befehl suchen …" role="combobox" aria-expanded="true" aria-controls="palette-list" aria-autocomplete="list" />
    <kbd class="rounded-md border border-line px-1.5 text-[11px] text-muted">Esc</kbd>
  </div>
  <ul id="palette-list" role="listbox" class="max-h-[50vh] overflow-y-auto p-2">
    {#each shown as i, n (i.label)}
      <li role="option" aria-selected={n === sel} data-sel={n === sel ? "" : undefined}>
        <button type="button" class="flex h-11 w-full items-center gap-3 rounded-xl px-3 text-left {n === sel ? 'bg-accent-soft' : ''}" onmousemove={() => (sel = n)} onclick={() => choose(i)}>
          <span class="{n === sel ? 'text-accent' : 'text-muted'}"><Icon name={i.icon} size={18} /></span>
          <span class="flex-1">{i.label}</span>
          <span class="text-xs text-muted">{i.hint}</span>
        </button>
      </li>
    {:else}
      <li class="px-3 py-8 text-center text-muted">Nichts gefunden.</li>
    {/each}
  </ul>
</dialog>
