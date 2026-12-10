<script>
  // Frei waehlbare LoRAs (Katalog-Eintraege der Basis des Workflows). Nichts wird stillschweigend geaendert:
  // Trigger-Woerter kommen nur per Klick in den Prompt, der Server prueft die Auswahl erneut.
  // `target`: Zustand mit { loras, scene, commercial } (Standard: Formular der Seite Erzeugen; Requisit/Ort/T2I haben ein eigenes).
  // `preselect`: Vorauswahl laut Manifest (slot.default) uebernehmen.
  // Erwachsenen-LoRAs (content "adult") liefert der Server nur bei gesetztem Haken NSFW (`target.nsfw`); er prueft beim Erzeugen erneut.
  import { untrack } from "svelte";
  import { api } from "@lib/api.js";
  import { form } from "@lib/store.svelte.js";
  import { toast } from "@lib/ui.svelte.js";
  import Icon from "@ui/Icon.svelte";
  import Badge from "../ui/Badge.svelte";
  import Button from "../ui/Button.svelte";
  import Checkbox from "../ui/Checkbox.svelte";
  import Note from "../ui/Note.svelte";

  let { workflowId, target = form, preselect = true } = $props();
  let catalog = $state.raw({ loras: [], max: 3 });
  let error = $state("");

  $effect(() => {
    const id = workflowId;
    const nsfw = !!target.nsfw;
    // Beim Umschalten von NSFW bleibt die bisherige Auswahl gleicher Dateien erhalten (neuer Workflow: frisch)
    const keep = untrack(() => (catalog.workflow === id ? new Map(target.loras.map((p) => [p.file, p])) : new Map()));
    if (!keep.size) target.loras = [];
    error = "";
    api("/api/loras?workflow=" + encodeURIComponent(id) + (nsfw ? "&nsfw=true" : "")).then((c) => {
      if (id !== workflowId || nsfw !== !!target.nsfw) return;
      catalog = { ...c, workflow: id };
      // Vorauswahl laut Manifest (slot.default): nur sichtbar vorbelegt, der Benutzer kann sie abwaehlen (ausser bei Pflicht-Slot)
      const pre = new Map((preselect && !keep.size ? c.slot?.default || [] : []).map((d) => [d.file, d.strength]));
      target.loras = c.loras.map((l) => keep.get(l.file) ?? { file: l.file, type: l.type, enabled: pre.has(l.file), strength: pre.get(l.file) ?? l.strength.default });
    }).catch((e) => (error = e.message));
  });

  const pick = (file) => target.loras.find((p) => p.file === file);
  const active = $derived(target.loras.filter((p) => p.enabled));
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
    if (target.scene.includes(trigger)) return;
    target.scene = target.scene.trim() ? `${target.scene.trimEnd()} ${trigger}` : trigger;
    toast(`Trigger „${trigger}“ am Ende des Prompts eingefügt.`);
  }
  const label = (l) => ({ getestet: "getestet", ungetestet: "ungetestet", nicht_geeignet: "nicht geeignet" })[l.test_status] + (l.test_date ? ` (${l.test_date})` : "");
</script>

{#if error}
  <Note tone="bad">{error}</Note>
{:else if catalog.loras.length}
  <details class="rounded-xl border border-line bg-bg/40 px-3 py-1">
    <summary class="cursor-pointer py-2 font-medium hover:text-accent">LoRAs{active.length ? ` (${active.length} aktiv)` : ""}{catalog.slot?.required ? " – Pflicht" : ""}</summary>
    <div class="flex flex-col gap-3 pt-1 pb-3">
      <p class="text-[12.5px] text-muted">Höchstens {catalog.max} gleichzeitig. Sie wirken zusätzlich zu den festen LoRAs des Workflows. Trigger-Wörter fügst du selbst in den Prompt ein.</p>
      <Checkbox bind:checked={target.commercial} label="Kommerzielles Projekt" hint="Sperrt LoRAs, deren Lizenz keine kommerzielle Nutzung erlaubt oder unbekannt ist." />
      {#each catalog.loras as l (l.file)}
        {@const p = pick(l.file)}
        {#if p}
          {@const blocked = (target.commercial && l.commercial !== true) || l.installed === false}
          <div class="flex flex-col gap-2 rounded-xl border p-3 transition-colors {p.enabled ? 'border-accent bg-accent-soft' : 'border-line'}">
            <Checkbox bind:checked={p.enabled} disabled={blocked || (!p.enabled && full)} label={l.file} hint="{l.type}{l.notes ? ` · ${l.notes}` : ''}" class="py-0 [&_span]:font-mono [&_span]:text-[13px]" />
            <div class="flex flex-wrap gap-1.5">
              <Badge tone={l.test_status === "getestet" ? "ok" : "warn"}><Icon name={l.test_status === "getestet" ? "check" : "alert"} size={12} />{label(l)}</Badge>
              {#if l.commercial === true}<Badge><Icon name="check" size={12} />kommerziell erlaubt</Badge>
              {:else}<Badge tone={target.commercial ? "bad" : "warn"}><Icon name="alert" size={12} />{l.commercial === false ? "nicht kommerziell" : "Lizenz unbekannt"}</Badge>{/if}
              {#if l.content === "adult"}<Badge tone="warn"><Icon name="alert" size={12} />Erwachsenen-Inhalt</Badge>{/if}
              {#if l.installed === false}<Badge tone="bad"><Icon name="alert" size={12} />Datei fehlt in ComfyUI</Badge>{/if}
            </div>
            {#if p.enabled}
              <label class="flex flex-col gap-1.5">
                <span class="text-[13px] text-muted">Stärke <b class="text-fg tabular-nums">{Number(p.strength).toFixed(2)}</b> (getestet: {l.strength.tested ?? "–"})</span>
                <input type="range" min={l.strength.min} max={l.strength.max} step="0.05" bind:value={p.strength} class="w-full accent-accent" />
              </label>
            {/if}
            {#if l.trigger}
              <div class="flex flex-wrap items-center gap-2">
                <span class="text-[12.5px] text-muted">Trigger: <span class="font-mono">{l.trigger}</span></span>
                <Button size="sm" variant="ghost" disabled={target.scene.includes(l.trigger)} onclick={() => insertTrigger(l.trigger)}>in Prompt einfügen</Button>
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
