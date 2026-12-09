<script>
  import { onMount } from "svelte";
  import { api } from "@lib/api.js";
  import { usable } from "@lib/labels.js";
  import { store, refreshStatus } from "@lib/store.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Page from "../ui/Page.svelte";
  import ComfyControl from "../system/ComfyControl.svelte";
  import Console from "../system/Console.svelte";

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
  const th = "border-b border-line py-2 pr-4 text-left text-[12.5px] font-medium text-muted";
  const td = "border-b border-line py-2.5 pr-4 align-top";
</script>

<Page title="System" max="max-w-[94rem]">
  {#snippet actions()}
    <Button disabled={checking} onclick={check}><Icon name="reload" size={16} />{checking ? "Prüft …" : "Neu prüfen"}</Button>
  {/snippet}
  {#if !store.online}<Note tone="bad">Der Studio-Server antwortet nicht. Die Angaben können veraltet sein.</Note>{/if}
  <div class="grid grid-cols-[minmax(300px,4fr)_minmax(0,8fr)] gap-x-10 gap-y-8 max-lg:grid-cols-1">
    <section><ComfyControl /></section>
    <section><Console /></section>
  </div>

  <section class="flex flex-col gap-3">
    <h2 class="text-lg font-semibold tracking-tight">Workflows</h2>
    <p class="text-muted">Modelldateien prüfst du unter <a class="text-fg underline" href="#/einstellungen?abschnitt=modelle">Einstellungen, Modelle</a>. Dort ist auch der Download-Katalog.</p>
    {#if nodes && !nodes.ok}<Note tone="warn">Die Nodes lassen sich gerade nicht prüfen, weil ComfyUI nicht antwortet.</Note>{/if}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div class="overflow-x-auto" tabindex="0" role="region" aria-label="Workflows">
      <table class="w-full min-w-[680px] border-collapse tabular-nums">
        <thead><tr><th class={th}>ID</th><th class={th}>Engine</th><th class={th}>Modus</th><th class={th}>Referenzen</th><th class={th}>Getestet</th><th class={th}>VRAM</th><th class={th}>Nodes</th></tr></thead>
        <tbody>
          {#each store.workflows as w (w.id)}
            {@const gone = missing.get(w.id) || []}
            <tr class={gone.length ? "bg-bad-fill/10" : ""}>
              <td class="{td} font-mono text-[12.5px] whitespace-nowrap">{w.id}</td><td class="{td} whitespace-nowrap">{w.engine}</td><td class="{td} whitespace-nowrap">{w.mode}</td><td class="{td} whitespace-nowrap">{w.refs.max}</td>
              <td class="{td} whitespace-nowrap">{w.tested || "–"}{#if w.experimental}<br /><Mark icon="alert" tone="warn" label="experimentell" />{/if}</td>
              <td class="{td} whitespace-nowrap">{w.min_vram_gb ? `ab ${w.min_vram_gb} GB` : "–"}{#if !usable(w)}<br /><span class="text-[12.5px] text-muted" title={w.reason}>gesperrt</span>{/if}</td>
              <td class={td}>
                {#if !nodes?.ok}<span class="text-muted">{nodes ? "nicht geprüft" : "…"}</span>
                {:else if gone.length}<Note tone="bad">Fehlt: {gone.join(", ")}</Note>
                {:else}<Mark icon="check" tone="ok" label="vollständig" />{/if}
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  </section>
</Page>
