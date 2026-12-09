<script>
  // Zwei Ergebnisse nebeneinander oder uebereinander. Entschieden wird nur per Klick (kein Tastenkuerzel).
  import { api, post, qs, resultImage } from "@lib/api.js";
  import { STATUS, baseName, similarity } from "@lib/labels.js";
  import { closeOverlay, swapOverlay } from "@lib/router.svelte.js";
  import { loadResults } from "@lib/store.svelte.js";
  import { fail, toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Facts from "../ui/Facts.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Segmented from "../ui/Segmented.svelte";

  let { a, b } = $props();
  let mode = $state("side");
  let cut = $state(50);
  let data = $state({}); // Pfad -> Ergebnis
  let errors = $state({});
  let saving = $state("");
  const sides = $derived([{ letter: "A", path: a }, { letter: "B", path: b }]);

  $effect(() => {
    for (const path of [a, b]) {
      api("/api/result?" + qs({ path }))
        .then((r) => (data[path] = r))
        .catch((e) => (errors[path] = e.message));
    }
  });

  async function setStatus(path, status) {
    saving = path;
    try {
      data[path] = await post("/api/review", { path, status }); // ohne „note“ bleibt die Notiz erhalten
      toast(`${baseName(path)}: ${STATUS[status].label}`);
      loadResults().catch(fail);
    } catch (e) {
      fail(e);
    }
    saving = "";
  }

  function drag(e) {
    if (e.type === "pointermove" && !(e.buttons & 1)) return;
    if (e.type === "pointerdown") e.currentTarget.setPointerCapture(e.pointerId);
    const r = e.currentTarget.getBoundingClientRect();
    cut = Math.round(Math.min(100, Math.max(0, (100 * (e.clientX - r.left)) / r.width)));
  }
  const letter = "pointer-events-none absolute top-3 grid size-7 place-items-center rounded-full bg-black/80 font-semibold text-white";
</script>

<Dialog full label="Vergleich" onclose={closeOverlay}>
  <div class="flex h-full flex-col overflow-y-auto max-md:h-auto max-md:overflow-visible">
    <header class="sticky top-0 z-10 flex flex-wrap items-center gap-x-4 gap-y-2 border-b border-line bg-surface py-2.5 pr-3.5 pl-6 max-md:px-2 max-md:pl-4">
      <h1 class="text-lg font-semibold tracking-tight max-md:order-[-2]">Vergleich</h1>
      <div class="w-[300px] max-md:w-full max-md:order-3"><Segmented label="Ansicht" hideLabel value={mode} onchange={(v) => (mode = v)} options={[["side", "Nebeneinander"], ["over", "Übereinander"]]} /></div>
      <Button variant="ghost" size="sm" onclick={() => swapOverlay({ vergleich: b, mit: a })}><Icon name="compare" size={16} />A und B tauschen</Button>
      <Button variant="ghost" size="icon" class="ml-auto max-md:order-[-1]" aria-label="Schließen" onclick={closeOverlay}><Icon name="x" /></Button>
    </header>

    {#if mode === "side"}
      <div class="grid h-[66dvh] flex-none grid-cols-2 gap-0.5 bg-mat max-md:h-[48dvh]">
        {#each sides as s (s.letter)}
          <div class="relative min-h-0 min-w-0 overflow-hidden bg-mat">
            <img class="absolute inset-0 size-full object-contain select-none" src={resultImage(s.path, true)} alt="{s.letter}: {baseName(s.path)}" />
            <span class="{letter} left-3">{s.letter}</span>
          </div>
        {/each}
      </div>
    {:else}
      <div class="flex h-[66dvh] flex-none flex-col bg-mat max-md:h-[48dvh]">
        <!-- Ziehen mit Maus oder Finger; per Tastatur über den Regler darunter. -->
        <div class="relative flex-1 cursor-ew-resize touch-pan-y overflow-hidden" role="presentation" onpointerdown={drag} onpointermove={drag}>
          <img class="absolute inset-0 size-full object-contain select-none" src={resultImage(b, true)} alt="B: {baseName(b)}" draggable="false" />
          <img class="absolute inset-0 size-full object-contain select-none" src={resultImage(a, true)} alt="A: {baseName(a)}" draggable="false" style:clip-path="inset(0 {100 - cut}% 0 0)" />
          <span class="pointer-events-none absolute inset-y-0 -ml-px w-0.5 bg-white shadow-[0_0_3px_#000]" style:left="{cut}%"></span>
          <span class="{letter} left-3">A</span><span class="{letter} right-3">B</span>
        </div>
        <label class="flex items-center gap-3 bg-surface px-6 py-2 font-medium max-md:px-4"><span>A</span><input type="range" min="0" max="100" class="min-h-7 flex-1 accent-accent" aria-label="Trennlinie: Anteil von A" aria-valuetext="{cut} Prozent A" bind:value={cut} /><span>B</span></label>
      </div>
    {/if}

    <div class="grid grid-cols-2 gap-8 px-6 pt-5 pb-8 max-md:grid-cols-1 max-md:gap-6 max-md:px-4">
      {#each sides as s (s.letter)}
        {@const d = data[s.path]}
        <section class="flex min-w-0 flex-col gap-3">
          {#if errors[s.path]}
            <Note tone="bad">{errors[s.path]}</Note>
          {:else if !d}
            <p class="text-muted">Wird geladen …</p>
          {:else}
            <div class="flex items-baseline justify-between gap-3 max-md:flex-col max-md:gap-1"><h2 class="text-[15px] font-semibold [overflow-wrap:anywhere]">{s.letter}: {d.name}</h2><Mark {...STATUS[d.status]} /></div>
            <div class="flex flex-wrap gap-2.5 max-md:flex-col">
              <Button variant="danger" disabled={!!saving} onclick={() => setStatus(s.path, "rejected")}><Icon name="x" size={16} />{s.letter} ablehnen</Button>
              <Button variant="approve" disabled={!!saving} onclick={() => setStatus(s.path, "approved")}><Icon name="check" size={16} />{s.letter} freigeben</Button>
              {#if d.status !== "unreviewed"}<Button variant="ghost" disabled={!!saving} onclick={() => setStatus(s.path, "unreviewed")}>Zurück auf ungeprüft</Button>{/if}
            </div>
            <Facts>
              <dt>Engine</dt><dd>{d.engine || "–"}</dd>
              <dt>Workflow</dt><dd class="font-mono text-[12.5px]">{d.workflow || "–"}</dd>
              <dt>Seed</dt><dd class="font-mono">{d.seed ?? "–"}</dd>
              <dt>Format</dt><dd>{d.format || "–"}</dd>
              {#if d.qc_similarity != null}<dt>Gesichtsmetrik</dt><dd><Mark {...similarity(d.qc_similarity)} /></dd>{/if}
              {#if d.meta?.models?.length}<dt>Modelle</dt><dd class="font-mono text-[12.5px]">{d.meta.models.join("\n")}</dd>{/if}
            </Facts>
            <div class="max-w-[78ch] rounded-xl bg-bg p-3.5 text-[13.5px] [overflow-wrap:anywhere] whitespace-pre-wrap">{d.meta?.prompt || "Kein Prompt gespeichert."}</div>
          {/if}
        </section>
      {/each}
    </div>
  </div>
</Dialog>
