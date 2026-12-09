<script>
  // Gesichter erkennen, Charakteren zuordnen und vergleichen. Nur ein Hinweis, keine Freigabe.
  import { tick } from "svelte";
  import { api, explain, post, qs } from "@lib/api.js";
  import { isModelFolder, num, similarity } from "@lib/labels.js";
  import { store, loadResults } from "@lib/store.svelte.js";
  import { fail, toast, unsaved } from "@lib/ui.svelte.js";
  import { fixes, fixState, openResult } from "@lib/facefix.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Facts from "../ui/Facts.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Section from "../ui/Section.svelte";
  import FaceFixDialog from "./FaceFixDialog.svelte";
  import Select from "../ui/Select.svelte";

  let { path, saved, faces = $bindable(), assign = $bindable(), active = $bindable(), onsaved } = $props();
  let busy = $state(""); // "" | "detect" | "compare"
  let error = $state("");
  let list = $state();
  let fixing = $state.raw(null); // { path, index, key, title, result } fuer den Korrektur-Dialog
  const FIX_STATES = {
    queued: { icon: "pending", tone: "warn", label: "wartet in der Warteschlange" },
    running: { icon: "pending", tone: "warn", label: "läuft" },
    done: { icon: "check", tone: "ok", label: "fertig" },
    cancelled: { icon: "minus", tone: "", label: "abgebrochen" },
    error: { icon: "alert", tone: "bad", label: "fehlgeschlagen" },
    unknown: { icon: "minus", tone: "", label: "Stand nicht bekannt" },
  };
  const mine = $derived(fixes.list.filter((f) => f.source === path));
  const results = $derived(saved?.qc_faces || []);
  const shown = $derived(faces?.path === path);
  const people = $derived(store.cards.filter((c) => c.category === "Charakter" && c.n_images > 0 && !isModelFolder(c)));
  const known = $derived(new Set(people.map((c) => c.key)));
  const named = $derived(Object.entries(assign).filter(([, key]) => known.has(key)).map(([i, key]) => ({ index: Number(i), key })));
  const resultFor = (i) => results.find((r) => r.index === i && r.key === assign[i]);
  const compact = (o) => JSON.stringify(Object.entries(o || {}).filter(([, v]) => v).sort());

  $effect(() => {
    unsaved.faces = shown && compact(assign) !== compact(saved?.faces_assigned);
    return () => (unsaved.faces = false);
  });
  $effect(() => {
    path;
    error = "";
    fixing = null;
  });
  // Klick auf einen Rahmen im Bild springt zur passenden Auswahl.
  $effect(() => {
    const i = active;
    if (i >= 0) tick().then(() => {
      const el = list?.querySelector(`[data-face="${i}"] select`);
      if (el && document.activeElement !== el) el.focus();
    });
  });

  async function detect() {
    const p = path;
    busy = "detect";
    store.qcBusy = p;
    error = "";
    try {
      const r = await api("/api/faces/detect?" + qs({ path: p }));
      if (p === path) {
        assign = { ...r.assigned };
        faces = { ...r, path: p };
      }
    } catch (e) {
      if (p === path) error = explain(e);
    }
    store.qcBusy = "";
    busy = "";
  }
  async function compare() {
    const p = path;
    busy = "compare";
    store.qcBusy = p;
    error = "";
    try {
      await post("/api/faces/compare", { path: p, assignments: named });
      toast("Gesichter verglichen und gespeichert.");
      await onsaved(p);
      if (p === path) assign = { ...(saved?.faces_assigned || {}) };
      if (store.resultsLoaded) loadResults().catch(fail);
    } catch (e) {
      if (p === path) error = explain(e);
      else fail(e);
    }
    store.qcBusy = "";
    busy = "";
  }
  function hide() {
    faces = null;
    assign = {};
    active = -1;
  }
</script>

{#snippet detail(r)}
  <div class="flex flex-wrap items-center gap-2">
    {#if r.similarity_max == null}<Mark icon="minus" label="kein Gesicht in den Kartenbildern" />{:else}<Mark {...similarity(r.similarity_max)} />{/if}
    <span class="text-[12.5px] text-muted">{r.size_px} px</span>
  </div>
  {#if r.hint}<Note tone="warn">{r.hint}</Note>{/if}
  {#if r.per_ref.length}
    <details>
      <summary class="cursor-pointer py-1 text-[13px] hover:text-accent">Einzelwerte ({r.per_ref.length})</summary>
      <p class="mb-2 text-[12.5px] text-muted">Es zählt der beste Wert. Mittel: {num(r.similarity_mean, 2)}</p>
      <Facts>{#each r.per_ref as x}<dt class="font-mono text-[12.5px]">{x.file}</dt><dd><Mark {...similarity(x.similarity)} /></dd>{/each}</Facts>
    </details>
  {/if}
{/snippet}

<Section title="Gesichter zuordnen">
  {#if error}<Note tone="bad">{error}</Note>{/if}
  {#if !shown}
    <p class="text-muted">Markiert alle Gesichter im Bild. Du ordnest sie Charakteren zu und vergleichst sie mit den Bildern der Karten.</p>
    <p class="text-[12.5px] text-muted">Braucht das Modell von InsightFace. Fehlt es, richtest du es unter <a class="underline" href="#/einstellungen">Einstellungen</a> ein.</p>
    {#each results as r (r.index)}
      <div class="flex flex-col gap-2 border-l-2 border-line pl-3 [overflow-wrap:anywhere]"><b class="font-medium">{r.index + 1}. {r.title}</b>{@render detail(r)}</div>
    {/each}
    <div><Button disabled={!!store.qcBusy} onclick={detect}><Icon name="scan" size={16} />{busy === "detect" ? "Sucht Gesichter …" : "Gesichter markieren"}</Button></div>
  {:else if !faces.faces.length}
    <p>In diesem Bild wurde kein Gesicht gefunden.</p>
    <div><Button variant="ghost" onclick={hide}>Schließen</Button></div>
  {:else}
    <p class="text-[12.5px] text-muted">Nummeriert von links nach rechts. Wählbar sind Charaktere, deren Karte Bilder hat.</p>
    <div class="flex flex-col gap-4" bind:this={list}>
      {#each faces.faces as f (f.index)}
        {@const r = resultFor(f.index)}
        <div class="flex flex-col gap-2 border-l-2 pl-3 transition-colors [overflow-wrap:anywhere] {f.index === active ? 'border-accent' : 'border-line'}" data-face={f.index}>
          <label class="flex flex-col gap-1.5"><span class="text-[13px] text-muted">Gesicht {f.index + 1}: Wer ist das?</span>
            <Select value={assign[f.index] || ""} disabled={busy === "compare"} onfocus={() => (active = f.index)} onchange={(e) => (assign = { ...assign, [f.index]: e.currentTarget.value })}>
              <option value="">Nicht zuordnen</option>
              {#if assign[f.index] && !known.has(assign[f.index])}<option value={assign[f.index]}>Karte fehlt oder hat keine Bilder</option>{/if}
              {#each people as c (c.key)}<option value={c.key}>{c.title}</option>{/each}
            </Select>
          </label>
          {#if r}{@render detail(r)}
          {:else if f.size_px < 110}<Note tone="warn">Nur {f.size_px} px groß. Unter 110 px ist der Vergleich unzuverlässig.</Note>{/if}
          <div><Button disabled={!known.has(assign[f.index]) || busy === "compare"} title={known.has(assign[f.index]) ? undefined : "Ordne dem Gesicht zuerst einen Charakter zu"}
            onclick={() => (fixing = { path, index: f.index, key: assign[f.index], title: people.find((c) => c.key === assign[f.index]).title, result: r })}><Icon name="face" size={16} />Gesicht korrigieren …</Button></div>
        </div>
      {/each}
    </div>
    {#if !people.length}<Note>Es gibt noch keine Charakterkarten.</Note>{/if}
    <div class="flex flex-wrap gap-2">
      <Button variant="primary" disabled={!named.length || !!store.qcBusy} onclick={compare}>{busy === "compare" ? "Vergleicht …" : "Vergleichen"}</Button>
      <Button variant="ghost" disabled={busy === "compare"} onclick={hide}>Markierungen ausblenden</Button>
    </div>
    <p class="text-[12.5px] text-muted">Zuordnung und Werte werden beim Vergleichen gespeichert. Ab 0,50 passt es, 0,35 bis 0,50 ist unsicher, darunter weicht es ab. Die Entscheidung triffst du.</p>
  {/if}
  {#each mine as f (f.id)}
    {@const state = fixState(f)}
    <div class="flex flex-col gap-2 border-l-2 border-line pl-3 [overflow-wrap:anywhere]">
      <div class="flex flex-wrap items-center gap-2"><b class="font-medium">Korrektur Gesicht {f.index + 1}, {f.title}</b><Mark {...FIX_STATES[state] || FIX_STATES.unknown} /></div>
      {#if f.problem}<Note tone={f.problem.tone}>{f.problem.text}</Note>{/if}
      {#if f.hint}<Note tone="warn">{f.hint}</Note>{/if}
      {#if f.error}<Note tone="bad">{f.error}</Note>{/if}
      {#if f.path}<div><Button variant="primary" onclick={() => openResult(f.path)}>Ergebnis öffnen</Button></div>
      {:else if state === "queued" || state === "running"}<p class="text-[12.5px] text-muted">Fortschritt und Abbrechen unter <a class="underline" href="#/warteschlange">Warteschlange</a></p>{/if}
    </div>
  {/each}
</Section>

{#if fixing && fixing.path === path}
  <FaceFixDialog path={fixing.path} index={fixing.index} cardKey={fixing.key} title={fixing.title} result={fixing.result} onclose={() => (fixing = null)} />
{/if}
