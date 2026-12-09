<script>
  import { moduleList } from "@lib/modules.svelte.js";
  import { store } from "@lib/store.svelte.js";
  import { duration } from "@lib/labels.js";
  import Icon from "@old/components/Icon.svelte";
  import Meter from "../ui/Meter.svelte";
  import ThemeToggle from "./ThemeToggle.svelte";

  let { page, onsearch } = $props();

  const running = $derived(store.job.state === "running");
  const part = $derived(running && store.job.max_steps > 0 ? Math.min(1, (store.job.step || 0) / store.job.max_steps) : null);
  const comfy = $derived(store.info?.comfy);
  const status = $derived(
    !store.online ? { tone: "bad", text: "Studio offline" }
    : !comfy ? { tone: "idle", text: "ComfyUI …" }
    : comfy.ok ? { tone: "ok", text: store.info.busy ? "ComfyUI aktiv" : "ComfyUI bereit" }
    : { tone: "bad", text: "ComfyUI aus" }
  );
  const dot = { ok: "bg-ok", bad: "bg-bad", idle: "bg-muted" };
  const all = $derived(moduleList().flatMap((m) => m.pages));
  const mobile = $derived(all.filter((p) => !p.topOnMobile));
  const top = $derived(all.filter((p) => p.topOnMobile));
</script>

<!-- Desktop: feste Seitenleiste; Tablet: nur Symbole -->
<aside class="fixed inset-y-3 left-3 z-20 hidden w-16 flex-col rounded-3xl border border-line bg-surface/85 p-2 shadow-glow backdrop-blur-xl md:flex lg:w-60 lg:p-3" aria-label="Hauptbereiche">
  <a href="#/" class="mb-3 flex items-center gap-2.5 rounded-2xl px-2 py-2 no-underline" aria-label="no0bz Production Studio, Start">
    <span class="grid size-9 flex-none place-items-center rounded-xl bg-accent text-sm font-bold text-on-accent">n0</span>
    <span class="hidden leading-tight lg:block"><b class="block text-[15px] font-semibold tracking-tight">no0bz</b><span class="text-xs text-muted">Production Studio</span></span>
  </a>

  <button type="button" onclick={onsearch} class="mb-3 flex h-10 items-center gap-2 rounded-xl border border-line bg-bg/60 px-3 text-muted transition-colors hover:border-line-strong hover:text-fg" aria-label="Suchen und Befehle (Strg+K)">
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m20 20-4-4"/></svg>
    <span class="hidden flex-1 text-left text-[13px] lg:block">Suchen …</span>
    <kbd class="hidden rounded-md border border-line px-1.5 text-[11px] lg:block">Strg K</kbd>
  </button>

  <nav class="-mx-1 flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-1 [scrollbar-width:none]">
    {#each moduleList() as m (m.id)}
      {#if m.pages.length}
        <div class="flex flex-col gap-0.5" role="group" aria-label={m.title}>
          {#if !(m.pages.length === 1 && m.pages[0].title === m.title)}
            <span class="hidden px-3 pb-1 text-[11px] font-semibold tracking-wider text-muted uppercase lg:block" title={m.description}>{m.title}</span>
          {/if}
          {#each m.pages as p (p.id)}
            {@const here = page?.id === p.id}
            <a
              href="#/{p.id}"
              aria-current={here ? "page" : undefined}
              title={p.title}
              class="group relative flex h-10 items-center gap-3 rounded-xl px-3 no-underline transition-colors duration-150 max-lg:justify-center {here ? 'bg-accent-soft text-fg' : 'text-muted hover:bg-hover hover:text-fg'}"
            >
              {#if here}<i class="absolute top-2.5 bottom-2.5 left-0 w-[3px] rounded-full bg-accent"></i>{/if}
              <span class="relative flex {here ? 'text-accent' : ''}"><Icon name={p.icon} size={20} />{#if p.badge}<p.badge />{/if}</span>
              <span class="hidden text-[13.5px] lg:block {here ? 'font-semibold' : 'font-medium'}">{p.title}</span>
            </a>
          {/each}
        </div>
      {/if}
    {/each}
  </nav>

  <div class="mt-3 flex flex-col gap-2.5 border-t border-line pt-3">
    {#if running}
      <a href="#/erzeugen" class="flex flex-col gap-2 rounded-2xl bg-bg/60 p-2.5 text-[12px] text-fg no-underline tabular-nums max-lg:items-center" title="Laufenden Auftrag ansehen">
        <span class="hidden items-center justify-between lg:flex"><b class="font-semibold">Auftrag läuft</b><span class="text-muted">{duration(store.job.elapsed)}</span></span>
        <Meter value={part} label="Auftragsfortschritt" class="w-full max-lg:w-7" />
        <span class="hidden text-muted lg:block">{store.job.results.length}/{store.job.summary?.count ?? "?"} fertig</span>
      </a>
    {/if}
    <a href="#/system" class="flex h-9 items-center gap-2.5 rounded-xl px-3 text-[12.5px] text-muted no-underline hover:bg-hover hover:text-fg max-lg:justify-center" title={comfy?.ok ? `ComfyUI ${comfy.version}, ${comfy.gpu}` : "Details unter System"}>
      <span class="size-2 flex-none rounded-full {dot[status.tone]} {status.tone === 'ok' ? 'shadow-[0_0_8px_var(--ok)]' : ''}"></span>
      <span class="hidden lg:block">{status.text}</span>
      <span class="sr-only lg:hidden">{status.text}</span>
    </a>
    <div class="hidden lg:block"><ThemeToggle /></div>
  </div>
</aside>

<!-- Handy: Leiste oben und unten -->
<header class="fixed inset-x-0 top-0 z-20 flex h-14 items-center gap-2 border-b border-line bg-[var(--glass)] px-4 backdrop-blur-xl md:hidden">
  <a href="#/" class="flex items-center gap-2 no-underline"><span class="grid size-8 place-items-center rounded-lg bg-accent text-xs font-bold text-on-accent">n0</span><b class="text-[15px] font-semibold tracking-tight">no0bz</b></a>
  <span class="ml-auto flex items-center gap-1">
    {#if running}<a href="#/erzeugen" class="w-14" aria-label="Laufenden Auftrag ansehen"><Meter value={part} label="Auftragsfortschritt" /></a>{/if}
    <button type="button" class="grid size-10 place-items-center rounded-xl text-muted hover:bg-hover" onclick={onsearch} aria-label="Suchen und Befehle">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m20 20-4-4"/></svg>
    </button>
    {#each top as p (p.id)}
      <a href="#/{p.id}" aria-label={p.title} aria-current={page?.id === p.id ? "page" : undefined} class="grid size-10 place-items-center rounded-xl text-muted no-underline hover:bg-hover aria-[current]:text-accent"><Icon name={p.icon} size={20} /></a>
    {/each}
  </span>
</header>
<nav class="fixed inset-x-0 bottom-0 z-20 flex overflow-x-auto border-t border-line bg-[var(--glass)] pb-[env(safe-area-inset-bottom)] backdrop-blur-xl [scrollbar-width:none] md:hidden" aria-label="Hauptbereiche">
  {#each mobile as p (p.id)}
    <a href="#/{p.id}" aria-current={page?.id === p.id ? "page" : undefined} class="flex min-w-[68px] flex-1 flex-col items-center gap-1 px-1 py-2 text-[11px] text-muted no-underline aria-[current]:font-semibold aria-[current]:text-fg">
      <span class="{page?.id === p.id ? 'text-accent' : ''}"><Icon name={p.icon} size={21} /></span>{p.title}
    </a>
  {/each}
</nav>
