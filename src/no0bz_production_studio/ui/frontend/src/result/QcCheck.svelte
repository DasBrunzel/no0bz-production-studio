<script>
  // Weitere Qualitaetspruefung: Format, Schaerfe, Belichtung und Referenzvergleiche. Nur Hinweise, keine Freigabe.
  import { explain, post } from "@lib/api.js";
  import { baseName } from "@lib/labels.js";
  import { fail, toast } from "@lib/ui.svelte.js";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Section from "../ui/Section.svelte";
  import Select from "../ui/Select.svelte";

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
  let maxObjects = $state(1);
  let confirming = $state(false);
  let fixBusy = $state(false);
  let started = $state("");
  const chosen = $derived(fixable.find((r) => r.i === (fixIndex >= 0 ? fixIndex : fixable[0]?.i)));
  $effect(() => {
    path;
    fixIndex = -1;
    segment = "";
    maxObjects = 1;
    confirming = false;
    started = "";
  });
  async function startFix() {
    const p = path;
    fixBusy = true;
    try {
      const r = await post("/api/qc/fix", { path: p, ref_index: chosen.i, segment, max_objects: maxObjects });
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
  // Schrift entfernen/ersetzen (Schilder, Plakate): ebenfalls nur nach Bestaetigung, neues ungeprueftes Bild.
  const textRow = $derived(result?.checks?.find((c) => c.area === "Text"));
  let txSegment = $state("lettering, shop sign, text");
  let txText = $state("");
  let txMax = $state(8);
  let txConfirming = $state(false);
  let txBusy = $state(false);
  let txStarted = $state("");
  $effect(() => {
    path;
    txSegment = "lettering, shop sign, text";
    txText = "";
    txMax = 8;
    txConfirming = false;
    txStarted = "";
  });
  async function startTextFix() {
    const p = path;
    txBusy = true;
    try {
      const r = await post("/api/qc/clean-text", { path: p, segment: txSegment, text: txText, max_objects: txMax });
      if (p === path) {
        txStarted = r.state === "queued" ? "Der Lauf wartet in der Warteschlange." : "Der Lauf läuft.";
        txConfirming = false;
        await onsaved?.(p);
      }
      toast(r.state === "queued" ? "Schrift-Korrektur eingereiht." : "Schrift-Korrektur gestartet.");
    } catch (e) {
      fail(e);
    }
    txBusy = false;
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

<Section title="Qualitätsprüfung">
  <p class="text-[12.5px] text-muted">Prüft Format, Schärfe und Belichtung und vergleicht Ort, Licht und Stil mit den Referenzen. Nur Hinweise: nichts wird freigegeben, abgelehnt oder korrigiert.</p>
  {#if error}<Note tone="bad">{error}</Note>{/if}
  {#if result}
    <div class="flex items-center gap-3"><span>Gesamt</span><Mark {...look(result.overall)} /></div>
    <div class="flex flex-col gap-2.5">
      {#each result.checks as c}
        <div class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3">
          <span class="truncate" title={c.reference}>{rowTitle(c)}</span>
          <span class="row-span-2"><Mark {...look(c.status)} /></span>
          <span class="text-[12.5px] text-muted">{detail(c)}</span>
        </div>
        {#if c.hint && c.status !== "ok"}<p class="-mt-1.5 text-[12.5px] text-muted">{c.hint}</p>{/if}
      {/each}
    </div>
    {#if result.missing_references}<Note tone="warn">{result.missing_references} Referenzbild(er) liegen nicht mehr am gespeicherten Ort und wurden nicht verglichen.</Note>{/if}
    {#if result.suggestions?.length}
      <Note tone="warn">
        <strong>Vorschlag</strong>
        {#each result.suggestions as s}<span class="block">{s}</span>{/each}
        <span class="block text-[12.5px] text-muted">Es wird nichts ausgeführt. Eine Korrektur startest du selbst und bestätigst sie.</span>
      </Note>
    {/if}
    <p class="text-[12.5px] text-muted">Grenzen: Der Ortsvergleich ist vorläufig kalibriert. Objekte und Kleidung zeigt der Bildvergleich nicht zuverlässig, dort bitte selbst prüfen. Licht und Stil erkennt nur grobe Abweichungen.</p>
  {/if}
  <div><Button disabled={busy} onclick={run}>{busy ? "Prüft …" : result ? "Neu prüfen" : "Prüfen"}</Button></div>

  {#if result}
    <details open={textRow?.status === "unsicher"}>
      <summary class="cursor-pointer py-1 font-medium hover:text-accent">Schrift entfernen oder ersetzen</summary>
      <div class="mt-2 flex flex-col gap-3">
        <p class="text-[12.5px] text-muted">Für verzerrte Schrift auf Schildern, Plakaten oder Bildschirmen: Der Bildteil wird erkannt (Maske), nur dort entfernt Qwen die Schrift oder schreibt deinen Text. Es entsteht ein neues, ungeprüftes Bild in Originalgröße (außerhalb des erkannten Bereichs pixelgleich); dieses Bild bleibt unverändert. Etwa ein bis zwei Minuten.</p>
        {#if saved?.qc_text_fix}<p class="text-[12.5px] text-muted">Zuletzt angefordert: „{saved.qc_text_fix.segment}“ {saved.qc_text_fix.text ? `mit Text „${saved.qc_text_fix.text}“` : "ohne Schrift"}.</p>{/if}
        <Field label="Wo steht die Schrift? (englische Stichwörter, mit Komma getrennt, z. B. lettering, shop sign, poster)">
          <Input maxlength="60" bind:value={txSegment} oninput={() => (txConfirming = false)} />
        </Field>
        <Field label="Neuer Text (leer lassen = Schrift entfernen)">
          <Input maxlength="40" bind:value={txText} oninput={() => (txConfirming = false)} />
        </Field>
        <Field label="Wie viele Treffer je Stichwort? (1 = nur der deutlichste, schärfer; 8 = alle Schilder im Bild)">
          <Select value={txMax} onchange={(e) => { txMax = Number(e.currentTarget.value); txConfirming = false; }}>
            {#each [1, 2, 3, 4, 5, 6, 7, 8] as n}<option value={n}>{n}</option>{/each}
          </Select>
        </Field>
        <p class="text-[12.5px] text-muted">Qwen bearbeitet einen Ausschnitt um alle Treffer. Liegen sie nah beieinander (z. B. ein Plakat), bleibt der Bereich fast so scharf wie das Bild; liegen sie quer über das Bild verteilt, wird er etwas weicher.</p>
        {#if txStarted}<Note tone="ok">{txStarted} Das neue Bild erscheint unter Ergebnisse als „ungeprüft“.</Note>{/if}
        {#if !txConfirming}
          <div><Button disabled={!txSegment.trim() || txBusy} onclick={() => (txConfirming = true)}>Weiter</Button></div>
        {:else}
          <Note tone="warn">
            Soll die Schrift auf „{txSegment.trim()}“{txMax > 1 ? ` (bis zu ${txMax} Treffer je Stichwort)` : " (je Stichwort nur der deutlichste Treffer)"} {txText.trim() ? `durch „${txText.trim()}“ ersetzt` : "entfernt"} werden? Nur der erkannte Bereich ändert sich; die Maske kann mehrere Schilder treffen oder danebenliegen, bitte das Ergebnis prüfen.
          </Note>
          <div class="grid grid-cols-2 gap-2">
            <Button disabled={txBusy} onclick={() => (txConfirming = false)}>Abbrechen</Button>
            <Button variant="primary" disabled={txBusy} onclick={startTextFix}>{txBusy ? "Startet …" : "Ja, starten"}</Button>
          </div>
        {/if}
      </div>
    </details>
  {/if}

  {#if result && fixable.length}
    <details>
      <summary class="cursor-pointer py-1 font-medium hover:text-accent">Korrektur vorbereiten</summary>
      <div class="mt-2 flex flex-col gap-3">
        <p class="text-[12.5px] text-muted">Ersetzt einen Teil dieses Bildes durch die gewählte Referenz (Segment-Swap). Es entsteht ein neues, ungeprüftes Bild in Originalgröße; außerhalb des erkannten Bereichs bleibt es pixelgleich, dieses Bild bleibt unverändert. Der Lauf dauert etwa ein bis zwei Minuten.</p>
        {#if saved?.qc_fix}<p class="text-[12.5px] text-muted">Zuletzt angefordert: „{saved.qc_fix.segment}“ mit {baseName(saved.qc_fix.reference || "")}.</p>{/if}
        <Field label="Referenz">
          <Select value={chosen?.i} onchange={(e) => { fixIndex = Number(e.currentTarget.value); confirming = false; }}>
            {#each fixable as r}<option value={r.i}>{ROLE[r.role] || r.role}: {r.name || baseName(r.file || "")}</option>{/each}
          </Select>
        </Field>
        <Field label="Was soll ersetzt werden? (englisches Stichwort, z. B. book, wall, jacket)">
          <Input maxlength="60" bind:value={segment} oninput={() => (confirming = false)} />
        </Field>
        <Field label="Wie viele Treffer je Stichwort? (1 = nur der deutlichste, bis 8 z. B. für zwei Schuhe)">
          <Select value={maxObjects} onchange={(e) => { maxObjects = Number(e.currentTarget.value); confirming = false; }}>
            {#each [1, 2, 3, 4, 5, 6, 7, 8] as n}<option value={n}>{n}</option>{/each}
          </Select>
        </Field>
        {#if started}<Note tone="ok">{started} Das neue Bild erscheint unter Ergebnisse als „ungeprüft“.</Note>{/if}
        {#if !confirming}
          <div><Button disabled={!segment.trim() || fixBusy} onclick={() => (confirming = true)}>Weiter</Button></div>
        {:else}
          <Note tone="warn">
            Wird „{segment.trim()}“{maxObjects > 1 ? ` (bis zu ${maxObjects} Treffer)` : ""} in diesem Bild durch {ROLE[chosen.role] || chosen.role} „{chosen.name || baseName(chosen.file || "")}“ ersetzt? Nur der erkannte Bereich ändert sich; die Maske kann danebenliegen, bitte das Ergebnis prüfen.
          </Note>
          <div class="grid grid-cols-2 gap-2">
            <Button disabled={fixBusy} onclick={() => (confirming = false)}>Abbrechen</Button>
            <Button variant="primary" disabled={fixBusy} onclick={startFix}>{fixBusy ? "Startet …" : "Ja, Korrektur starten"}</Button>
          </div>
        {/if}
      </div>
    </details>
  {/if}
</Section>
