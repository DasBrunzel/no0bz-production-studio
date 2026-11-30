<script>
  // Nummerierte Rahmen auf dem Bild. Bedient wird alles auch ueber die Liste rechts.
  import { similarity } from "../lib/labels.js";
  import { store } from "../lib/store.svelte.js";

  let { faces, assign, results, active, onpick } = $props();
  const [w, h] = $derived(faces.size);
  const font = $derived(Math.max(w, h) / 38);

  const marks = $derived(faces.faces.map((f) => {
    const key = assign[f.index];
    const r = key && results?.find((x) => x.index === f.index && x.key === key);
    const who = key && store.cards.find((c) => c.key === key)?.title;
    const s = r && similarity(r.similarity_max);
    const [x1, y1, x2, y2] = f.bbox;
    // Name ueber, Ergebnis unter dem Rahmen: schmale Beschriftungen, die sich seltener ueberdecken.
    const name = [f.index + 1, who].filter(Boolean).join("  ");
    const value = !s ? "" : r.similarity_max == null ? "nicht vergleichbar" : s.label;
    const end = x1 + Math.max(name.length, value.length) * font * 0.6 > w;
    return {
      ...f, x: x1, y: y1, bw: x2 - x1, bh: y2 - y1, tone: s?.tone || "",
      name, value, tx: end ? x2 : x1, anchor: end ? "end" : "start",
      top: Math.max(y1 - font * 0.45, font), bottom: Math.min(y2 + font * 1.15, h - font * 0.3),
    };
  }));
</script>

<svg viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet" aria-hidden="true">
  {#each marks as m (m.index)}
    <g class={m.tone} class:active={m.index === active}>
      <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
      <rect x={m.x} y={m.y} width={m.bw} height={m.bh} onclick={() => onpick(m.index)} />
      <text x={m.tx} y={m.top} text-anchor={m.anchor} font-size={font}>{m.name}</text>
      {#if m.value}<text x={m.tx} y={m.bottom} text-anchor={m.anchor} font-size={font}>{m.value}</text>{/if}
    </g>
  {/each}
</svg>

<style>
  svg { display: block; width: 100%; height: 100%; }
  g { --c: #fff; }
  .ok { --c: #74e09c; } .warn { --c: #ffe36b; } .bad { --c: #ff8a80; }
  rect { fill: transparent; stroke: var(--c); stroke-width: 2px; vector-effect: non-scaling-stroke; pointer-events: all; cursor: pointer; filter: drop-shadow(0 0 2px #000); }
  .active rect { stroke-width: 5px; }
  text { fill: var(--c); font-weight: 650; paint-order: stroke; stroke: rgb(0 0 0 / 0.85); stroke-width: 0.28em; stroke-linejoin: round; white-space: pre; }
</style>
