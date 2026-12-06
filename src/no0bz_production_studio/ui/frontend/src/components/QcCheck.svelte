<script>
  // Weitere Qualitaetspruefung: Format, Schaerfe, Belichtung und Referenzvergleiche. Nur Hinweise, keine Freigabe, keine Korrektur.
  import { explain, post } from "../lib/api.js";
  import { baseName } from "../lib/labels.js";
  import { fail, toast } from "../lib/ui.svelte.js";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let { path, saved, refs = [], onsaved } = $props();
  let busy = $state(false);
  let error = $state("");

  const result = $derived(saved?.qc_check);
  const STATE = {
    ok: { icon: "check", tone: "ok", label: "passt" },
    unsicher: { icon: "alert", tone: "warn", label: "unsicher" },
    abweichung: { icon: "x", tone: "bad", label: "weicht ab" },
    nicht_geprueft: { icon: "minus", tone: "", label: "nicht beurteilt" },
  };
  const look = (s) => STATE[s] || STATE.nicht_geprueft;
  const num = (v, d = 2) => v.toLocaleString("de-DE", { minimumFractionDigits: d, maximumFractionDigits: d });
  const ROLE = { location: "Ort", object: "Objekt", outfit: "Kleidung", lighting: "Licht", style: "Stil" };

  function detail(c) {
    if (c.similarity != null) return "Ähnlichkeit " + num(c.similarity);
    if (c.distance != null) return "Farbabstand " + num(c.distance);
    if (c.area === "Ausgabeformat" && c.size) return c.size.join(" × ") + " px";
    if (c.area === "Schaerfe" && c.value != null) return "Wert " + num(c.value, 0);
    if (c.area === "Komposition" && c.faces != null) return c.faces + (c.faces === 1 ? " Gesicht geprüft" : " Gesichter geprüft");
    if (c.area === "Belichtung" && c.clipped != null) return "Schwarz/Weiß " + num(c.clipped * 100, 0) + " %";
    return "";
  }
  const rowTitle = (c) => (c.area === "Referenz" ? `${ROLE[c.role] || c.role}: ${c.name || baseName(c.reference || "")}` : c.area === "Schaerfe" ? "Schärfe" : c.area);

  // Korrekturlauf: nur nach ausdruecklicher Bestaetigung; es entsteht immer ein neues, ungeprueftes Bild.
  const fixable = $derived(refs.map((r, i) => ({ ...r, i })).filter((r) => ["location", "object", "outfit"].includes(r.role)));
  let fixIndex = $state(-1);
  let segment = $state("");
  let confirming = $state(false);
  let fixBusy = $state(false);
  let started = $state("");
  const chosen = $derived(fixable.find((r) => r.i === (fixIndex >= 0 ? fixIndex : fixable[0]?.i)));

  $effect(() => {
    path;
    fixIndex = -1;
    segment = "";
    confirming = false;
    started = "";
  });

  async function startFix() {
    const p = path;
    fixBusy = true;
    try {
      const r = await post("/api/qc/fix", { path: p, ref_index: chosen.i, segment });
      if (p === path) {
        started = r.state === "queued" ? "Die Korrektur wartet in der Warteschlange." : "Die Korrektur läuft.";
        confirming = false;
        await onsaved?.(p);
      }
      toast(r.state === "queued" ? "Korrektur eingereiht." : "Korrektur gestartet.");
    } catch (e) {
      fail(e);
    }
    fixBusy = false;
  }

  async function run() {
    const p = path;
    busy = true;
    error = "";
    try {
      await post("/api/qc/check", { path: p });
      if (p === path) await onsaved?.(p);
      toast("Qualitätsprüfung fertig.");
    } catch (e) {
      error = explain(e);
      fail(e);
    }
    busy = false;
  }
</script>

<section>
  <h2>Qualitätsprüfung</h2>
  <p class="muted small">Prüft Format, Schärfe und Belichtung und vergleicht Ort, Licht und Stil mit den Referenzen. Nur Hinweise: nichts wird freigegeben, abgelehnt oder korrigiert.</p>
  {#if error}<Note tone="bad">{error}</Note>{/if}
  {#if result}
    <div class="row"><span>Gesamt</span><Mark {...look(result.overall)} /></div>
    {#each result.checks as c}
      <div class="qcrow">
        <span class="name" title={c.reference}>{rowTitle(c)}</span>
        <span class="muted small">{detail(c)}</span>
        <Mark {...look(c.status)} />
      </div>
      {#if c.hint && c.status !== "ok"}<p class="muted small hint">{c.hint}</p>{/if}
    {/each}
    {#if result.missing_references}<Note tone="warn">{result.missing_references} Referenzbild(er) liegen nicht mehr am gespeicherten Ort und wurden nicht verglichen.</Note>{/if}
    {#if result.suggestions?.length}
      <Note tone="warn">
        <strong>Vorschlag</strong>
        {#each result.suggestions as s}<div>{s}</div>{/each}
        <div class="muted small">Es wird nichts ausgeführt. Eine Korrektur startest du selbst und bestätigst sie.</div>
      </Note>
    {/if}
    <p class="muted small">Grenzen: Der Ortsvergleich ist vorläufig kalibriert. Objekte und Kleidung zeigt der Bildvergleich nicht zuverlässig, dort bitte selbst prüfen. Licht und Stil erkennt nur grobe Abweichungen.</p>
  {/if}
  <div><button type="button" class="btn" disabled={busy} onclick={run}>{busy ? "Prüft …" : result ? "Neu prüfen" : "Prüfen"}</button></div>

  {#if result && fixable.length}
    <details class="fix">
      <summary>Korrektur vorbereiten</summary>
      <div class="fixbody">
      <p class="muted small">Ersetzt einen Teil dieses Bildes durch die gewählte Referenz (Segment-Swap). Es entsteht ein neues, ungeprüftes Bild; dieses Bild bleibt unverändert. Der Lauf dauert etwa ein bis zwei Minuten.</p>
      {#if saved?.qc_fix}<p class="muted small">Zuletzt angefordert: „{saved.qc_fix.segment}“ mit {baseName(saved.qc_fix.reference || "")}.</p>{/if}
      <label class="field">
        <span>Referenz</span>
        <select value={chosen?.i} onchange={(e) => { fixIndex = Number(e.currentTarget.value); confirming = false; }}>
          {#each fixable as r}<option value={r.i}>{ROLE[r.role] || r.role}: {r.name || baseName(r.file || "")}</option>{/each}
        </select>
      </label>
      <label class="field">
        <span>Was soll ersetzt werden? (englisches Stichwort, z. B. book, wall, jacket)</span>
        <input class="input" maxlength="60" bind:value={segment} oninput={() => (confirming = false)} />
      </label>
      {#if started}<Note tone="ok">{started} Das neue Bild erscheint unter Ergebnisse als „ungeprüft“.</Note>{/if}
      {#if !confirming}
        <div><button type="button" class="btn" disabled={!segment.trim() || fixBusy} onclick={() => (confirming = true)}>Weiter</button></div>
      {:else}
        <Note tone="warn">
          Wird „{segment.trim()}“ in diesem Bild durch {ROLE[chosen.role] || chosen.role} „{chosen.name || baseName(chosen.file || "")}“ ersetzt? Nur der erkannte Bereich ändert sich; die Maske kann danebenliegen, bitte das Ergebnis prüfen.
        </Note>
        <div class="pair">
          <button type="button" class="btn" disabled={fixBusy} onclick={() => (confirming = false)}>Abbrechen</button>
          <button type="button" class="btn" disabled={fixBusy} onclick={startFix}>{fixBusy ? "Startet …" : "Ja, Korrektur starten"}</button>
        </div>
      {/if}
      </div>
    </details>
  {/if}
</section>

<style>
  .qcrow { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 2px 12px; align-items: center; }
  .qcrow .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .qcrow .muted { grid-column: 1; }
  .qcrow :global(.mark) { grid-column: 2; grid-row: 1 / span 2; }
  .hint { margin: 0 0 4px; }
  .fix > summary { cursor: pointer; }
  .fixbody { display: flex; flex-direction: column; gap: 8px; margin-top: 8px; }
  .pair { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
</style>
