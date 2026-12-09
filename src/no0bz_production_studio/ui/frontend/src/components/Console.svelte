<script>
  import { onMount, tick } from "svelte";
  import { explain } from "../lib/api.js";
  import { consoleLog as log } from "../lib/console.svelte.js";
  import Icon from "./Icon.svelte";
  import Note from "./Note.svelte";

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
</script>

<div class="head">
  <h2>Konsole</h2>
  <button type="button" class="btn quiet" aria-pressed={log.paused} onclick={() => log.toggle()}>
    <Icon name={log.paused ? "play" : "pause"} size={16} />
    {log.paused ? (log.held.length ? `Fortsetzen (${log.held.length} neu)` : "Fortsetzen") : "Pause"}
  </button>
  <button type="button" class="btn quiet" disabled={!log.lines.length && !log.held.length} title="Leert nur die Anzeige" onclick={() => log.clear()}>
    <Icon name="trash" size={16} />Leeren
  </button>
</div>
{#if error}<Note tone="warn">{error}</Note>{/if}
<div class="wrap">
  <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
  <div class="term" bind:this={el} onscroll={scrolled} tabindex="0" role="log" aria-live="off" aria-label="Ausgabe von ComfyUI">
    {#each log.lines as line (line.key)}
      <div class={line.level}>{#each line.parts as p}<span class={p.color} class:bold={p.bold}>{p.text}</span>{:else}&nbsp;{/each}</div>
    {:else}
      <div class="dim">Noch keine Ausgabe. Hier erscheint, was ComfyUI nach dem Start über diese Seite meldet.</div>
    {/each}
  </div>
  {#if !follow}
    <button type="button" class="btn end" onclick={() => { follow = true; toEnd(); }}><Icon name="down" size={16} />Zum Ende</button>
  {/if}
</div>

<style>
  .head { display: flex; align-items: center; gap: 4px; }
  .head h2 { margin-right: auto; }
  .wrap { position: relative; }
  /* Die Konsole bleibt in beiden Darstellungen dunkel. */
  .term { height: min(52vh, 480px); overflow: auto; overscroll-behavior: contain; padding: 12px 14px; border-radius: var(--r); background: #0d0e0f; color: #d5d7da; color-scheme: dark; font: 12.5px/1.55 var(--mono); tab-size: 4; }
  .term div { white-space: pre-wrap; overflow-wrap: anywhere; }
  .dim { color: #94989e; }
  .bold { font-weight: 700; }
  .c0 { color: #94989e; } .c1 { color: #f08a80; } .c2 { color: #7fcf9a; } .c3 { color: #e6d36a; }
  .c4 { color: #8ab4f0; } .c5 { color: #d3a0e6; } .c6 { color: #7accd6; } .c7 { color: #eceded; }
  .warning, .warning span { color: #ffa24a; }
  .error, .error span { color: #f58a80; }
  .end { position: absolute; right: 20px; bottom: 14px; }
</style>
