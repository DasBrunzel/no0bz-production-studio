<script>
  // Frei waehlbare LoRAs (Katalog-Eintraege der Basis des Workflows). Nichts wird stillschweigend geaendert:
  // Trigger-Woerter kommen nur per Klick in den Prompt, der Server prueft die Auswahl erneut.
  import { api } from "../lib/api.js";
  import { form } from "../lib/store.svelte.js";
  import { toast } from "../lib/ui.svelte.js";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let { workflowId } = $props();
  let catalog = $state.raw({ loras: [], max: 3 });
  let error = $state("");

  $effect(() => {
    const id = workflowId;
    form.loras = [];
    catalog = { loras: [], max: 3 };
    error = "";
    api("/api/loras?workflow=" + encodeURIComponent(id)).then((c) => {
      if (id !== workflowId) return;
      catalog = c;
      // Vorauswahl laut Manifest (slot.default): nur sichtbar vorbelegt, der Benutzer kann sie abwaehlen (ausser bei Pflicht-Slot)
      const pre = new Map((c.slot?.default || []).map((d) => [d.file, d.strength]));
      form.loras = c.loras.map((l) => ({ file: l.file, enabled: pre.has(l.file), strength: pre.get(l.file) ?? l.strength.default }));
    }).catch((e) => (error = e.message));
  });

  const pick = (file) => form.loras.find((p) => p.file === file);
  const active = $derived(form.loras.filter((p) => p.enabled));
  const full = $derived(active.length >= (catalog.max || 3));
  const sum = $derived(active.reduce((a, p) => a + Math.abs(Number(p.strength) || 0), 0));
  const names = $derived(new Map(catalog.loras.map((l) => [l.file, l])));

  /** Konflikte zwischen gewaehlten LoRAs (Dateiname oder "type:<typ>"). */
  const conflicts = $derived.by(() => {
    const out = [];
    for (const p of active) {
      const e = names.get(p.file);
      for (const c of e?.conflicts || []) {
        const hit = active.filter((o) => o !== p && (c.startsWith("type:") ? names.get(o.file)?.type === c.slice(5) : o.file === c));
        if (hit.length) out.push(`${p.file} verträgt sich nicht mit ${hit.map((h) => h.file).join(", ")} (${c}).`);
      }
    }
    return out;
  });

  function insertTrigger(trigger) {
    if (form.scene.includes(trigger)) return;
    form.scene = form.scene.trim() ? `${form.scene.trimEnd()} ${trigger}` : trigger;
    toast(`Trigger „${trigger}“ am Ende des Prompts eingefügt.`);
  }
  const label = (l) => ({ getestet: "getestet", ungetestet: "ungetestet", nicht_geeignet: "nicht geeignet" })[l.test_status] + (l.test_date ? ` (${l.test_date})` : "");
</script>

{#if error}
  <Note tone="bad">{error}</Note>
{:else if catalog.loras.length}
  <details class="loras">
    <summary>LoRAs{active.length ? ` (${active.length} aktiv)` : ""}{catalog.slot?.required ? " – Pflicht" : ""}</summary>
    <div class="stack">
      <p class="muted small">Höchstens {catalog.max} gleichzeitig. Sie wirken zusätzlich zu den festen LoRAs des Workflows. Trigger-Wörter fügst du selbst in den Prompt ein.</p>
      <label class="check"><input type="checkbox" bind:checked={form.commercial} /><span>Kommerzielles Projekt<small>Sperrt LoRAs, deren Lizenz keine kommerzielle Nutzung erlaubt oder unbekannt ist.</small></span></label>
      {#each catalog.loras as l (l.file)}
        {@const p = pick(l.file)}
        {#if p}
          {@const blocked = (form.commercial && l.commercial !== true) || l.installed === false}
          <div class="lora" class:on={p.enabled}>
            <label class="check">
              <input type="checkbox" bind:checked={p.enabled} disabled={blocked || (!p.enabled && full)} />
              <span><b class="mono">{l.file}</b><small>{l.type}{l.notes ? ` · ${l.notes}` : ""}</small></span>
            </label>
            <div class="row marks">
              <Mark icon={l.test_status === "getestet" ? "check" : "alert"} tone={l.test_status === "getestet" ? "" : "warn"} label={label(l)} />
              {#if l.commercial === true}<Mark icon="check" label="kommerziell erlaubt" />
              {:else}<Mark icon="alert" tone={form.commercial ? "bad" : "warn"} label={l.commercial === false ? "nicht kommerziell" : "Lizenz unbekannt"} />{/if}
              {#if l.installed === false}<Mark icon="alert" tone="bad" label="Datei fehlt in ComfyUI" />{/if}
            </div>
            {#if p.enabled}
              <label class="field"><span>Stärke <b>{Number(p.strength).toFixed(2)}</b> (getestet: {l.strength.tested ?? "–"})</span>
                <input type="range" min={l.strength.min} max={l.strength.max} step="0.05" bind:value={p.strength} />
              </label>
            {/if}
            {#if l.trigger}
              <div class="row">
                <span class="muted small">Trigger: <span class="mono">{l.trigger}</span></span>
                <button type="button" class="btn quiet" disabled={form.scene.includes(l.trigger)} onclick={() => insertTrigger(l.trigger)}>in Prompt einfügen</button>
              </div>
            {/if}
          </div>
        {/if}
      {/each}
      {#each conflicts as c}<Note tone="warn">{c}</Note>{/each}
      {#if sum > 2}<Note tone="warn">Summe der Stärken {sum.toFixed(2)} (über 2,0): Das Bild kann verfälscht werden.</Note>{/if}
    </div>
  </details>
{/if}

<style>
  .lora { display: flex; flex-direction: column; gap: 6px; padding: 8px 10px; border: 1px solid var(--line); border-radius: var(--r); }
  .lora.on { border-color: var(--select); }
  .marks { flex-wrap: wrap; gap: 6px; }
  /* lange Dateinamen und Notizen umbrechen statt die Seite zu verbreitern (375 px) */
  .lora span, .lora b, .lora small { min-width: 0; overflow-wrap: anywhere; }
</style>
