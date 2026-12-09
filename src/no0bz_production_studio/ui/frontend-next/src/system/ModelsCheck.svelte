<script>
  import { api, explain } from "@lib/api.js";
  import { store } from "@lib/store.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";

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
  const th = "border-b border-line py-1.5 pr-3.5 text-left align-top text-[12.5px] font-medium text-muted";
  const td = "border-b border-line py-1.5 pr-3.5 text-left align-top [overflow-wrap:anywhere]";
</script>

<div class="flex flex-col gap-3">
  <div><Button disabled={busy} onclick={check}><Icon name="reload" size={16} />{busy ? "Prüft …" : "Modelle prüfen"}</Button></div>
  {#if error}<Note tone="warn">{error}</Note>{/if}
  {#if result}
    <div>
      {#if result.missing.length}
        <Mark icon="alert" tone="warn" label={result.missing.length === 1 ? "1 Datei fehlt" : `${result.missing.length} Dateien fehlen`} />
      {:else}
        <Mark icon="check" tone="ok" label="Alle Modelldateien gefunden" />
      {/if}
    </div>
    {#each engines as [engine, list] (engine)}
      {@const bad = list.filter((w) => !w.ok)}
      <details open={bad.length > 0}>
        <summary class="cursor-pointer py-1">{store.info.engines[engine]?.replace(/ \(.*/, "") || engine}: {list.length - bad.length} von {list.length} vollständig</summary>
        <div class="overflow-x-auto">
          <table class="w-full border-collapse">
            <thead><tr><th class={th}>Workflow</th><th class={th}>Fehlende Dateien</th></tr></thead>
            <tbody>
              {#each list as w (w.id)}
                <tr>
                  <td class="{td} font-mono text-[12.5px]">{w.id}</td>
                  <td class={td}>{#if w.ok}<Mark icon="check" tone="ok" label="keine" />{:else}<ul class="m-0 list-none p-0 font-mono text-[12.5px] text-warn">{#each w.missing as m}<li>{m}</li>{/each}</ul>{/if}</td>
                </tr>
              {/each}
            </tbody>
          </table>
        </div>
      </details>
    {/each}
    <p class="text-[12.5px] text-muted">Fehlt in ComfyUI die passende Lade-Node, gelten auch vorhandene Dateien als fehlend. Die Nodes prüfst du unter <a class="text-fg underline" href="#/system">System</a>. Fehlende Dateien lädst du im Download-Katalog darunter.</p>
  {/if}
</div>
