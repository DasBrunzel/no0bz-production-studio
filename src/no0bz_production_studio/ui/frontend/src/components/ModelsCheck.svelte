<script>
  import { api, explain } from "../lib/api.js";
  import { store } from "../lib/store.svelte.js";
  import Icon from "./Icon.svelte";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let result = $state.raw(null);
  let error = $state("");
  let busy = $state(false);

  const engines = $derived.by(() => {
    const of = new Map(store.workflows.map((w) => [w.id, w.engine]));
    return Object.entries(Object.groupBy(result?.workflows || [], (w) => of.get(w.id) || "andere"));
  });

  async function check() {
    busy = true;
    error = "";
    try {
      result = await api("/api/models/check");
    } catch (e) {
      error = explain(e);
      result = null;
    }
    busy = false;
  }
</script>

<div class="stack">
  <div><button type="button" class="btn" disabled={busy} onclick={check}><Icon name="reload" size={16} />{busy ? "Prüft …" : "Modelle prüfen"}</button></div>
  {#if error}<Note tone="warn">{error}</Note>{/if}
  {#if result}
    {#if result.missing.length}
      <Mark icon="alert" tone="warn" label={result.missing.length === 1 ? "1 Datei fehlt" : `${result.missing.length} Dateien fehlen`} />
    {:else}
      <Mark icon="check" tone="ok" label="Alle Modelldateien gefunden" />
    {/if}
    {#each engines as [engine, list] (engine)}
      {@const bad = list.filter((w) => !w.ok)}
      <details open={bad.length > 0}>
        <summary>{store.info.engines[engine]?.replace(/ \(.*/, "") || engine}: {list.length - bad.length} von {list.length} vollständig</summary>
        <div class="scroll">
          <table>
            <thead><tr><th>Workflow</th><th>Fehlende Dateien</th></tr></thead>
            <tbody>
              {#each list as w (w.id)}
                <tr>
                  <td class="mono">{w.id}</td>
                  <td>{#if w.ok}<Mark icon="check" tone="ok" label="keine" />{:else}<ul class="mono">{#each w.missing as m}<li>{m}</li>{/each}</ul>{/if}</td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
      </details>
    {/each}
    <p class="muted small">Fehlt in ComfyUI die passende Lade-Node, gelten auch vorhandene Dateien als fehlend. Die Nodes prüfst du unter <a href="#/system">System</a>. Fehlende Dateien lädst du im Download-Katalog darunter.</p>
  {/if}
</div>

<style>
  .scroll { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; }
  th, td { padding: 7px 14px 7px 0; border-bottom: 1px solid var(--line); text-align: left; vertical-align: top; overflow-wrap: anywhere; }
  th { color: var(--muted); font-weight: 500; font-size: 12.5px; }
  ul { margin: 0; padding: 0; list-style: none; color: var(--warn); }
</style>
