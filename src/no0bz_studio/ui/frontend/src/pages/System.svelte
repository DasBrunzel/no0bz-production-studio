<script>
  import { onMount } from "svelte";
  import { api } from "../lib/api.js";
  import { store, refreshStatus } from "../lib/store.svelte.js";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import ThemeSwitch from "../components/ThemeSwitch.svelte";

  let nodes = $state.raw(null);
  let checking = $state(false);
  const c = $derived(store.info.comfy);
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
</script>

<header class="toolbar">
  <h1>System</h1>
  <button type="button" class="btn" disabled={checking} onclick={check}><Icon name="reload" />{checking ? "Prüft …" : "Neu prüfen"}</button>
</header>

<div class="stack page">
  <div class="top">
    <section class="stack">
      <h2>ComfyUI</h2>
      {#if !store.online}
        <Note tone="bad">Der Studio-Server antwortet nicht. Die Angaben unten können veraltet sein.</Note>
      {/if}
      {#if c.ok}
        <Mark icon="check" tone="ok" label={store.info.busy ? "Erreichbar, Auftrag läuft" : "Erreichbar und frei"} />
        <dl class="facts">
          <dt>Version</dt><dd>{c.version}</dd>
          <dt>Grafikkarte</dt><dd>{c.gpu}</dd>
          <dt>Freier VRAM</dt><dd>{c.vram_free_mib.toLocaleString("de-DE")} MiB</dd>
          <dt>Adresse</dt><dd class="mono">{store.info.comfy_url}</dd>
        </dl>
      {:else}
        <Note tone="bad">{c.error}</Note>
      {/if}
      <p class="muted small">Das Studio startet, beendet oder ändert ComfyUI nicht.</p>
    </section>
    <section class="stack">
      <h2>Darstellung</h2>
      <div><ThemeSwitch /></div>
      <p class="muted small">Gilt nur in diesem Browser.</p>
    </section>
  </div>

  <section class="stack">
    <h2>Workflows</h2>
    {#if nodes && !nodes.ok}<Note tone="warn">Die Nodes lassen sich gerade nicht prüfen, weil ComfyUI nicht antwortet.</Note>{/if}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div class="scroll" tabindex="0" role="region" aria-label="Workflows">
      <table>
        <thead><tr><th>ID</th><th>Engine</th><th>Modus</th><th>Referenzen</th><th>Getestet</th><th>Nodes</th></tr></thead>
        <tbody>
          {#each store.workflows as w (w.id)}
            {@const gone = missing.get(w.id) || []}
            <tr class:broken={gone.length}>
              <td class="mono">{w.id}</td><td>{w.engine}</td><td>{w.mode}</td><td>{w.refs.max}</td><td>{w.tested || "–"}</td>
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
  .page { gap: 40px; max-width: 1100px; }
  .top { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(320px, 100%), 1fr)); gap: 32px 48px; }
  .top > section { justify-content: flex-start; }
  .scroll { overflow-x: auto; }
  table { width: 100%; min-width: 680px; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 9px 16px 9px 0; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; }
  th { color: var(--muted); font-weight: 500; font-size: 12.5px; }
  .broken td { background: color-mix(in srgb, var(--bad) 8%, transparent); }
</style>
