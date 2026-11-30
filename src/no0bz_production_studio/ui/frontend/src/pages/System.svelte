<script>
  import { onMount } from "svelte";
  import { api } from "../lib/api.js";
  import { store, refreshStatus } from "../lib/store.svelte.js";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import ComfyControl from "../components/ComfyControl.svelte";
  import { usable } from "../lib/labels.js";
  import Console from "../components/Console.svelte";

  let nodes = $state.raw(null);
  let checking = $state(false);
  const reachable = $derived(store.info.comfy.ok);
  const missing = $derived(new Map((nodes?.workflows || []).map((w) => [w.id, w.missing])));

  async function check() {
    checking = true;
    await refreshStatus();
    try {
      nodes = await api("/api/nodes");
    } catch (e) {
      nodes = { ok: false, error: e.message, workflows: [] };
    }
    checking = false;
  }
  onMount(check);
  // Nach Start oder Ende von ComfyUI die Nodes neu pruefen
  let was = store.info.comfy.ok;
  $effect(() => {
    if (reachable !== was) {
      was = reachable;
      check();
    }
  });
</script>

<header class="toolbar">
  <h1>System</h1>
  <button type="button" class="btn" disabled={checking} onclick={check}><Icon name="reload" />{checking ? "Prüft …" : "Neu prüfen"}</button>
</header>

<div class="stack page">
  {#if !store.online}<Note tone="bad">Der Studio-Server antwortet nicht. Die Angaben können veraltet sein.</Note>{/if}
  <div class="top">
    <section class="stack"><ComfyControl /></section>
    <section class="stack"><Console /></section>
  </div>

  <section class="stack">
    <h2>Workflows</h2>
    <p class="muted">Modelldateien prüfst du unter <a href="#/einstellungen?abschnitt=modelle">Einstellungen, Modelle</a>. Dort ist auch der Download-Katalog.</p>
    {#if nodes && !nodes.ok}<Note tone="warn">Die Nodes lassen sich gerade nicht prüfen, weil ComfyUI nicht antwortet.</Note>{/if}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div class="scroll" tabindex="0" role="region" aria-label="Workflows">
      <table>
        <thead><tr><th>ID</th><th>Engine</th><th>Modus</th><th>Referenzen</th><th>Getestet</th><th>VRAM</th><th>Nodes</th></tr></thead>
        <tbody>
          {#each store.workflows as w (w.id)}
            {@const gone = missing.get(w.id) || []}
            <tr class:broken={gone.length}>
              <td class="mono">{w.id}</td><td>{w.engine}</td><td>{w.mode}</td><td>{w.refs.max}</td><td>{w.tested || "–"}{#if w.experimental}<br /><Mark icon="alert" tone="warn" label="experimentell" />{/if}</td>
              <td>{w.min_vram_gb ? `ab ${w.min_vram_gb} GB` : "–"}{#if !usable(w)}<br /><span class="muted small" title={w.reason}>gesperrt</span>{/if}</td>
              <td>
                {#if !nodes?.ok}<span class="muted">{nodes ? "nicht geprüft" : "…"}</span>
                {:else if gone.length}<Note tone="bad">Fehlt: {gone.join(", ")}</Note>
                {:else}<Mark icon="check" tone="ok" label="vollständig" />{/if}
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
</div>

<style>
  .page { gap: 40px; max-width: 1500px; }
  .top { display: grid; grid-template-columns: minmax(300px, 4fr) minmax(0, 8fr); gap: 32px 40px; }
  .top > section { justify-content: flex-start; }
  .scroll { overflow-x: auto; }
  table { width: 100%; min-width: 680px; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 9px 16px 9px 0; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }
  th { color: var(--muted); font-weight: 500; font-size: 12.5px; }
  td:not(:last-child) { white-space: nowrap; }
  .broken td { background: color-mix(in srgb, var(--bad) 8%, transparent); }
  @media (max-width: 1000px) { .top { grid-template-columns: minmax(0, 1fr); } }
</style>
