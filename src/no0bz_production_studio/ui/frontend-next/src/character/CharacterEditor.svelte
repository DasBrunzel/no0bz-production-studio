<script>
  // Charakter-Editor, Stufe 1: Referenzpaket aus einem Foto, Schritt fuer Schritt. Freigeben nur per Klick.
  import { onMount } from "svelte";
  import { api, cardImage, post, resultImage } from "@lib/api.js";
  import { duration, phaseLabel } from "@lib/labels.js";
  import { openOverlay } from "@lib/router.svelte.js";
  import { loadCards, store, watch } from "@lib/store.svelte.js";
  import { ask, fail, toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Select from "../ui/Select.svelte";

  let { cardKey } = $props();
  let s = $state.raw(null);
  let error = $state("");
  let photo = $state("");
  let busy = $state("");
  let background = $state("");
  let details = $state("");
  let expressions = $state(["", "", "", ""]);

  async function load() {
    try {
      const d = await api("/api/character/editor?key=" + encodeURIComponent(cardKey));
      s = d;
      if (!photo) photo = d.photo || d.images[0] || "";
      if (!background) background = d.defaults.background;
      if (!expressions[0]) expressions = [...d.defaults.expressions];
      error = "";
    } catch (e) {
      error = e.message;
    }
  }
  onMount(() => {
    load();
    const t = setInterval(() => (s?.steps.some((x) => x.status === "running") || s?.upscale_sources?.some((x) => x.status === "running") || s?.videos?.some((x) => x.status === "running")) && load(), 3000);
    return () => clearInterval(t);
  });
  $effect(() => {
    cardKey;
    s = null;
    photo = "";
    load();
  });

  const running = (step) => store.job.state === "running" && store.job.summary?.editor?.step === step.id && store.job.summary.editor.key === cardKey;
  async function start(step) {
    busy = step.id;
    try {
      s = await post("/api/character/editor/start", { key: cardKey, step: step.id, photo, background, details, expressions });
      await watch();
      toast(`${step.title} gestartet (ca. ${step.minutes} Minuten).`);
    } catch (e) {
      fail(e);
    }
    busy = "";
  }
  async function decide(step, decision) {
    if (decision === "reject" && !(await ask({ title: `${step.title} verwerfen?`, text: "Das Ergebnis wird als abgelehnt markiert und nicht in die Kartenmappe gelegt. Du kannst den Schritt neu erzeugen.", confirm: "Verwerfen", danger: true }))) return;
    busy = step.id;
    try {
      s = await post("/api/character/editor/decide", { key: cardKey, step: step.id, decision });
      if (decision === "approve") {
        toast(`${step.title} freigegeben und in die Kartenmappe gelegt.`);
        loadCards().catch(() => {});
      }
    } catch (e) {
      fail(e);
    }
    busy = "";
  }
  let exp = $state.raw(null);
  let chosen = $state([]);
  let exported = $state.raw(null);
  const approvedKey = $derived([...(s?.steps || []).map((x) => x.id + ":" + x.status + ":" + x.approved), ...(s?.upscale_sources || []).map((x) => x.id + ":" + x.approved)].join("|"));
  $effect(() => {
    approvedKey;
    loadExport();
  });
  async function loadExport() {
    try {
      const d = await api("/api/character/export?key=" + encodeURIComponent(cardKey));
      exp = d;
      const ids = new Set(d.candidates.map((c) => c.id));
      const keep = chosen.filter((i) => ids.has(i));
      chosen = keep.length || chosen.length ? keep : d.candidates.filter((c) => c.default).map((c) => c.id).slice(0, d.max_images);
    } catch {
      exp = null;
    }
  }
  function toggle(id) {
    if (chosen.includes(id)) chosen = chosen.filter((i) => i !== id);
    else if (chosen.length < exp.max_images) chosen = [...chosen, id];
  }
  async function doExport() {
    busy = "export";
    try {
      exported = await post("/api/character/export", { key: cardKey, ids: chosen });
      toast(`Exportiert: ${exported.files.length} Bilder im Ordner ${exported.folder}.`);
    } catch (e) {
      fail(e);
    }
    busy = "";
  }
  async function upscale(src) {
    busy = "up:" + src.id;
    try {
      s = await post("/api/character/upscale", { key: cardKey, id: src.id });
      await watch();
      toast("Hochskalieren gestartet (ca. 30 Sekunden).");
    } catch (e) {
      fail(e);
    }
    busy = "";
  }
  async function upDecide(src, decision) {
    if (decision === "reject" && !(await ask({ title: "Hochskaliertes Bild verwerfen?", text: "Es wird als abgelehnt markiert und nicht in die Kartenmappe gelegt. Du kannst es neu erzeugen.", confirm: "Verwerfen", danger: true }))) return;
    busy = "up:" + src.id;
    try {
      s = await post("/api/character/upscale/decide", { key: cardKey, id: src.id, decision });
      if (decision === "approve") {
        toast("Freigegeben und in die Kartenmappe gelegt.");
        loadCards().catch(() => {});
      }
    } catch (e) {
      fail(e);
    }
    busy = "";
  }
  let fixRef = $state("");
  const portraits = $derived((exp?.candidates || []).filter((c) => c.id.startsWith("closeups:") || c.id.startsWith("expressions:")));
  $effect(() => {
    if (!fixRef && portraits.length) fixRef = portraits[0].id;
  });
  async function fixClip(v) {
    if (!(await ask({ title: "Gesicht im Clip korrigieren?", text: `Jedes Bild des Clips wird einzeln korrigiert (ca. 30 Sekunden je Bild, ein Clip mit 22 Bildern braucht etwa 11 Minuten). Es entsteht ein neuer, ungeprüfter Clip; das Original bleibt.`, confirm: "Korrigieren" }))) return;
    busy = "fix:" + v.job;
    try {
      await post("/api/clips/face-fix", { path: v.result, key: cardKey, ref_id: fixRef });
      await watch();
      toast("Korrektur gestartet (ein Auftrag in der Warteschlange).");
    } catch (e) {
      fail(e);
    }
    busy = "";
  }
  let action = $state("");
  let vsize = $state("klein");
  let frames = $state(22);
  const SIZES = { klein: "klein (640 x 352, ca. 1 Minute)", mittel: "mittel (1152 x 640, ca. 2,5 Minuten)" };
  const LENGTHS = { 22: "ca. 1 Sekunde", 39: "ca. 1,6 Sekunden", 56: "ca. 2,3 Sekunden" };
  const vrunning = $derived(!!s?.videos?.some((v) => v.status === "running"));
  async function makeClip() {
    busy = "video";
    try {
      s = await post("/api/character/video", { key: cardKey, ids: chosen, action, size: vsize, frames: Number(frames) });
      await watch();
      toast("Clip gestartet (ein Auftrag in der Warteschlange).");
    } catch (e) {
      fail(e);
    }
    busy = "";
  }
  const bgOf = (c) => `background-image:url("${cardImage(cardKey, c.file)}");` + (c.part === null ? "background-size:contain;" : `background-size:400% 100%;background-position:${(c.part * 100) / 3}% 0;`);
  const STATUS = {
    none: null,
    running: { icon: "pending", tone: "", label: "läuft oder wartet" },
    review: { icon: "alert", tone: "warn", label: "wartet auf deine Entscheidung" },
    approved: { icon: "check", tone: "ok", label: "freigegeben" },
    rejected: { icon: "x", tone: "", label: "verworfen" },
    failed: { icon: "alert", tone: "bad", label: "fehlgeschlagen" },
    cancelled: { icon: "minus", tone: "", label: "abgebrochen" },
  };
  const small = "text-[12.5px] text-muted";
  const stepCls = "flex flex-col gap-3 border-t border-line py-4";
  const preview = "block w-fit max-w-full cursor-zoom-in overflow-hidden rounded-xl border border-line bg-mat p-0";
  const cands = "grid grid-cols-[repeat(auto-fill,minmax(130px,1fr))] gap-2.5";
  const cand = (on) => `relative flex cursor-pointer flex-col gap-1 rounded-xl border-2 p-1.5 ${on ? "border-accent" : "border-line"}`;
</script>

{#if error}
  <Note tone="bad">{error}</Note>
{:else if !s}
  <p class="text-muted">Wird geladen …</p>
{:else}
  <section class="flex flex-col gap-4 border-t border-line pt-6">
    <div class="flex items-center justify-between gap-3">
      <h2 class="text-lg font-semibold tracking-tight">{s.card.title}</h2>
      <Button variant="ghost" href={s.youth ? "#/charakter?bereich=kinder" : "#/charakter"}>Zurück zur Auswahl</Button>
    </div>
    {#if !s.allowed}<Note tone="warn">{s.reason}</Note>{/if}
    {#if s.youth}
      <Note>Kinder-/Jugend-Figur: nur erfundene Figuren, vollständig bekleidet, alle Texte werden streng geprüft. Alle Schritte laufen nur über diesen Bereich; die Gesichts-Korrektur gibt es nur für Ergebnisse von hier, ohne Zusatzanweisung und nur im Foto-Stil (bei Illustrationen erkennt die Gesichtserkennung keine Gesichter).</Note>
    {/if}
    {#if s.card.origin === "real_photo"}
      <Note>Diese Karte gilt als Foto einer realen Person: Das Paket entsteht nur jugendfrei, und nur mit Personen, die zugestimmt haben.</Note>
    {/if}

    <div class="flex flex-col gap-3">
      <h3 class="text-[15px] font-semibold">1. Foto der Figur</h3>
      <p class={small}>Ein Ganzkörperfoto, klar sichtbar, einfacher Hintergrund, Hände unten. Das Foto bleibt unverändert.</p>
      <div class="flex flex-wrap gap-2.5" role="radiogroup" aria-label="Foto der Figur">
        {#each s.images as img (img)}
          <label class="relative h-32 w-24 cursor-pointer overflow-hidden rounded-xl border-2 bg-mat {photo === img ? 'border-accent' : 'border-line'}">
            <input type="radio" name="photo" value={img} bind:group={photo} class="absolute inset-0 opacity-0" />
            <img src={cardImage(cardKey, img)} alt={img} loading="lazy" class="size-full object-cover" />
          </label>
        {/each}
      </div>
    </div>

    {#each s.steps as step, i (step.id)}
      {@const mark = STATUS[step.status]}
      <div class="{stepCls} {step.available ? '' : 'opacity-60'}">
        <div class="flex flex-wrap items-center gap-3">
          <h3 class="text-[15px] font-semibold">{i + 2}. {step.title}</h3>
          {#if mark}<Mark {...mark} />{/if}
          <span class={small}>ca. {step.minutes} Minuten</span>
        </div>
        <p class={small}>{step.text}</p>
        {#if !step.available}
          <p class="text-muted">Zuerst den Charakterbogen erzeugen und freigeben.</p>
        {:else}
          {#if step.id === "sheet"}
            <Field label="Hintergrund"><Input maxlength="200" bind:value={background} /></Field>
            <Field label="Was das Foto nicht zeigt (optional, Englisch, z. B. &quot;a scar over the left eyebrow&quot;)"><Input maxlength="200" bind:value={details} /></Field>
          {:else if step.id === "closeups"}
            <Field label="Hintergrund"><Input maxlength="200" bind:value={background} /></Field>
          {:else}
            <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
              {#each expressions as _, k}
                <Field label="Ausdruck {k + 1}"><Input maxlength="200" bind:value={expressions[k]} /></Field>
              {/each}
            </div>
            <p class={small}>Trägt die Figur eine Brille, schreibe dazu z. B. "keeps the sunglasses on". Bei starken Ausdrücken lässt das Modell sie sonst manchmal weg.</p>
          {/if}
          <div class="flex flex-wrap items-center gap-3">
            <Button variant="primary" disabled={!s.allowed || !photo || step.status === "running" || busy === step.id} onclick={() => start(step)}>
              <Icon name="play" size={16} />{step.status === "none" ? "Erzeugen" : "Neu erzeugen"}
            </Button>
            {#if step.status === "running"}<a class="underline" href="#/warteschlange">Warteschlange ansehen</a>{/if}
          </div>
          {#if running(step)}
            <p class={small}>{phaseLabel(store.job.phase)}{store.job.max_steps ? `, Schritt ${store.job.step} von ${store.job.max_steps}` : ""}, {duration(store.job.elapsed)}</p>
          {/if}
          {#if step.error}<Note tone="bad">{step.error}</Note>{/if}
          {#if step.status === "review" && step.result}
            <button type="button" class={preview} aria-label="Ergebnis groß ansehen" onclick={() => openOverlay({ ergebnis: step.result })}>
              <img src={resultImage(step.result)} alt="Ergebnis {step.title}" class="block max-h-[420px] max-w-full object-contain" />
            </button>
            <div class="flex flex-wrap gap-2">
              <Button variant="approve" disabled={busy === step.id} onclick={() => decide(step, "approve")}><Icon name="check" size={16} />Freigeben, in die Kartenmappe legen</Button>
              <Button disabled={busy === step.id} onclick={() => decide(step, "reject")}><Icon name="x" size={16} />Verwerfen</Button>
            </div>
          {/if}
          {#if step.status === "approved" && step.approved}
            <button type="button" class={preview} aria-label="Freigegebenes Bild ansehen" onclick={() => openOverlay({ karte: cardKey, bild: step.approved })}>
              <img src={cardImage(cardKey, step.approved)} alt="Freigegeben: {step.title}" class="block max-h-[420px] max-w-full object-contain" />
            </button>
            <p class={small}>In der Kartenmappe als <span class="font-mono">{step.approved}</span> (Gruppe „Referenzpaket“).</p>
          {/if}
        {/if}
      </div>
    {/each}

    {#if s.upscale_sources?.length}
      <div class={stepCls}>
        <h3 class="text-[15px] font-semibold">Hochskalieren (2x, SeedVR2, optional)</h3>
        <p class={small}>Macht ein einzelnes Paketbild doppelt so groß und schärfer (ca. 30 Sekunden). Der ganze Charakterbogen geht nicht (zu groß für 8 GB). Das Gesicht kann dabei leicht abweichen (gemessen etwa 0,07 weniger Ähnlichkeit); prüfe das Ergebnis. Freigabe legt eine Kopie in die Kartenmappe und macht sie im Export wählbar.</p>
        <div class={cands}>
          {#each s.upscale_sources as u (u.id)}
            <div class={cand(u.status === "approved")}>
              <span class="block h-[110px] rounded-xl bg-mat bg-center bg-no-repeat" style={bgOf(u)}></span>
              <span class="text-[12.5px]">{u.label}</span>
              {#if u.status === "running"}<Mark icon="pending" label="läuft oder wartet" />{/if}
              {#if u.status === "approved"}<Mark icon="check" tone="ok" label="freigegeben" />{/if}
              {#if u.status === "failed"}<Mark icon="alert" tone="bad" label="fehlgeschlagen" />{/if}
              {#if u.status === "review" && u.result}
                <button type="button" class={preview} aria-label="Ergebnis groß ansehen" onclick={() => openOverlay({ ergebnis: u.result })}><img class="max-h-[110px]" src={resultImage(u.result)} alt="Hochskaliert" /></button>
                <Button size="sm" variant="approve" disabled={busy === "up:" + u.id} onclick={() => upDecide(u, "approve")}>Freigeben</Button>
                <Button size="sm" disabled={busy === "up:" + u.id} onclick={() => upDecide(u, "reject")}>Verwerfen</Button>
              {:else if u.status !== "running"}
                <Button size="sm" disabled={!s.allowed || busy === "up:" + u.id || s.upscale_sources.some((x) => x.status === "running")} onclick={() => upscale(u)}>{u.status === "none" || u.status === "approved" ? "Hochskalieren" : "Neu hochskalieren"}</Button>
              {/if}
              {#if u.error}<span class="text-[12.5px]">{u.error}</span>{/if}
            </div>
          {/each}
        </div>
      </div>
    {/if}

    {#if exp && exp.candidates.length}
      <div class={stepCls}>
        <h3 class="text-[15px] font-semibold">Export für Ref2Video (MiniMax H3)</h3>
        <p class={small}>Wähle bis zu {exp.max_images} Bilder (Reihenfolge = Reihenfolge deiner Klicks = Bildnummer im Prompt). Die Close-up- und Ausdrucks-Reihen werden in einzelne Quadrate zerlegt, weil die Reihe das erlaubte Seitenverhältnis überschreitet. Es entsteht ein neuer Ordner in der Kartenmappe mit den Bildern und einer Liste; Originale bleiben unverändert.</p>
        <div class={cands}>
          {#each exp.candidates as c (c.id)}
            {@const idx = chosen.indexOf(c.id)}
            <label class={cand(idx >= 0)}>
              <input type="checkbox" class="absolute inset-0 opacity-0" checked={idx >= 0} disabled={idx < 0 && chosen.length >= exp.max_images} onchange={() => toggle(c.id)} />
              <span class="block h-[110px] rounded-xl bg-mat bg-center bg-no-repeat" style={bgOf(c)}></span>
              <span class="text-[12.5px]">{idx >= 0 ? idx + 1 + ". " : ""}{c.label}</span>
            </label>
          {/each}
        </div>
        <div><Button variant="primary" disabled={!chosen.length || busy === "export"} onclick={doExport}><Icon name="check" size={16} />{chosen.length} Bilder exportieren</Button></div>
        <h3 class="mt-2 text-[15px] font-semibold">Kurzer Clip aus diesen Bildern (Ref2Video, ohne Ton)</h3>
        <p class={small}>Nimmt die oben gewählten Bilder (2 bis 5) als Referenzen. Der Clip erscheint unter Ergebnisse und hier; Freigabe nur per Klick im Betrachter. Die Gesichtstreue ist mäßig (siehe Modelltests); größere Auflösung hilft.</p>
        <Field label="Handlung (Englisch, optional, z. B. &quot;waves at the camera&quot;)"><Input maxlength="200" placeholder="walks slowly toward the camera and smiles a little" bind:value={action} /></Field>
        <div class="grid grid-cols-2 gap-3 max-md:grid-cols-1">
          <Field label="Größe"><Select bind:value={vsize}>{#each Object.entries(SIZES) as [k, v]}<option value={k}>{v}</option>{/each}</Select></Field>
          <Field label="Länge"><Select bind:value={frames}>{#each Object.entries(LENGTHS) as [k, v]}<option value={Number(k)}>{v}</option>{/each}</Select></Field>
        </div>
        <div class="flex flex-wrap items-center gap-3">
          <Button variant="primary" disabled={chosen.length < 2 || chosen.length > 5 || vrunning || busy === "video"} onclick={makeClip}><Icon name="play" size={16} />Clip erzeugen ({chosen.length} Bilder)</Button>
          {#if chosen.length < 2 || chosen.length > 5}<span class={small}>2 bis 5 Bilder wählen</span>{/if}
          {#if vrunning}<a class="underline" href="#/warteschlange">Warteschlange ansehen</a>{/if}
        </div>
        {#each s.videos || [] as v (v.job)}
          <div class="flex flex-wrap items-center gap-3">
            {#if v.status === "running"}<Mark icon="pending" label="Clip läuft oder wartet" />{:else if v.status === "failed"}<Mark icon="alert" tone="bad" label="fehlgeschlagen" />{:else if v.status === "cancelled"}<Mark icon="minus" label="abgebrochen" />{/if}
            {#if v.result}
              <button type="button" class={preview} aria-label="Clip ansehen" onclick={() => openOverlay({ ergebnis: v.result })}><img class="max-h-[110px]" src={resultImage(v.result)} alt="Clip" /></button>
            {/if}
            <span class={small}>{v.action} · {v.size} · {LENGTHS[v.frames]}</span>
            {#if v.result && v.status === "done" && portraits.length && s.style !== "illustration"}
              <Select class="!w-auto" bind:value={fixRef} aria-label="Porträt für die Gesichts-Korrektur">{#each portraits as p (p.id)}<option value={p.id}>{p.label}</option>{/each}</Select>
              <Button size="sm" variant="ghost" disabled={busy === "fix:" + v.job} onclick={() => fixClip(v)}>Gesicht korrigieren</Button>
            {/if}
          </div>
          {#if v.error}<Note tone="bad">{v.error}</Note>{/if}
        {/each}
        {#if exported}
          <Note tone={exported.warnings.length ? "warn" : "ok"}>Exportiert in <span class="font-mono">{exported.folder}</span> (Kartenmappe): {exported.files.map((f) => f.file).join(", ")}, dazu liste.md.{#each exported.warnings as w} {w}{/each}</Note>
        {/if}
      </div>
    {/if}
  </section>
{/if}
