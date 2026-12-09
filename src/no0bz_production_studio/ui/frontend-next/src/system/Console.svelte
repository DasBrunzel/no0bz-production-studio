<script>
  import { onMount, tick } from "svelte";
  import { explain } from "@lib/api.js";
  import { consoleLog as log } from "@lib/console.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Note from "../ui/Note.svelte";

  let el = $state();
  let follow = $state(true); // endet beim Hochscrollen, beginnt wieder am unteren Rand
  let error = $state("");

  onMount(() => {
    let timer;
    let stopped = false;
    const loop = async () => {
      try {
        if (!document.hidden) await log.poll();
        error = "";
      } catch (e) {
        error = explain(e);
      }
      if (!stopped) timer = setTimeout(loop, error ? 5000 : 1000);
    };
    loop();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  });

  $effect(() => {
    log.lines;
    if (follow) tick().then(toEnd);
  });
  function toEnd() {
    if (el) el.scrollTop = el.scrollHeight;
  }
  function scrolled() {
    if (!el) return;
    follow = el.scrollHeight - el.scrollTop - el.clientHeight < 24;
  }
  const colors = { c0: "text-[#94989e]", c1: "text-[#f08a80]", c2: "text-[#7fcf9a]", c3: "text-[#e6d36a]", c4: "text-[#8ab4f0]", c5: "text-[#d3a0e6]", c6: "text-[#7accd6]", c7: "text-[#eceded]" };
</script>

<div class="flex flex-col gap-4">
  <div class="flex items-center gap-1">
    <h2 class="mr-auto text-lg font-semibold tracking-tight">Konsole</h2>
    <Button variant="ghost" size="sm" aria-pressed={log.paused} onclick={() => log.toggle()}>
      <Icon name={log.paused ? "play" : "pause"} size={16} />
      {log.paused ? (log.held.length ? `Fortsetzen (${log.held.length} neu)` : "Fortsetzen") : "Pause"}
    </Button>
    <Button variant="ghost" size="sm" disabled={!log.lines.length && !log.held.length} title="Leert nur die Anzeige" onclick={() => log.clear()}>
      <Icon name="trash" size={16} />Leeren
    </Button>
  </div>
  {#if error}<Note tone="warn">{error}</Note>{/if}
  <div class="relative">
    <!-- Die Konsole bleibt in beiden Darstellungen dunkel. -->
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div class="h-[min(52vh,480px)] overflow-auto overscroll-contain rounded-xl bg-[#0d0e0f] px-3.5 py-3 font-mono text-[12.5px] leading-[1.55] text-[#d5d7da] [color-scheme:dark] [tab-size:4]" bind:this={el} onscroll={scrolled} tabindex="0" role="log" aria-live="off" aria-label="Ausgabe von ComfyUI">
      {#each log.lines as line (line.key)}
        <div class="[overflow-wrap:anywhere] whitespace-pre-wrap {line.level === 'warning' ? 'text-[#ffa24a]' : line.level === 'error' ? 'text-[#f58a80]' : ''}">{#each line.parts as p}<span class="{colors[p.color] || ''} {p.bold ? 'font-bold' : ''}">{p.text}</span>{:else}&nbsp;{/each}</div>
      {:else}
        <div class="text-[#94989e]">Noch keine Ausgabe. Hier erscheint, was ComfyUI nach dem Start über diese Seite meldet.</div>
      {/each}
    </div>
    {#if !follow}
      <Button class="absolute right-5 bottom-3.5" onclick={() => { follow = true; toEnd(); }}><Icon name="down" size={16} />Zum Ende</Button>
    {/if}
  </div>
</div>
