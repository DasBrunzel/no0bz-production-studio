<script>
  import { tick } from "svelte";
  import { api, post, refImage } from "@lib/api.js";
  import { roleLabel, usable } from "@lib/labels.js";
  import { checkSize } from "@lib/sizes.js";
  import VarField from "../generate/VarField.svelte";
  import { store, form, generate, requestBody, startsNow } from "@lib/store.svelte.js";
  import Icon from "@ui/Icon.svelte";
  import Badge from "../ui/Badge.svelte";
  import Button from "../ui/Button.svelte";
  import Card from "../ui/Card.svelte";
  import Checkbox from "../ui/Checkbox.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Note from "../ui/Note.svelte";
  import Segmented from "../ui/Segmented.svelte";
  import Select from "../ui/Select.svelte";
  import Textarea from "../ui/Textarea.svelte";
  import JobPanel from "../generate/JobPanel.svelte";
  import LoraPicker from "../generate/LoraPicker.svelte";
  import RefPicker from "../generate/RefPicker.svelte";
  import SceneTools from "../generate/SceneTools.svelte";
  import SizePicker from "../generate/SizePicker.svelte";

  let picking = $state(false);
  let pickingPose = $state(false);
  let preview = $state.raw(null);
  let previewError = $state("");
  let previewFor = $state("");
  let previewing = $state(false);
  let previewOpen = $state(true);
  let previewBox = $state();
  let jobBox = $state();
  let previewRun = 0;

  const expert = $derived(!!store.info.expert);
  // Normal nur Workflows der gewaehlten Engine, im Experten-Modus alle (nach Engine gruppiert).
  const groups = $derived(Object.entries(Object.groupBy(store.workflows.filter((w) => expert || w.engine === form.engine), (w) => w.engine)));
  const workflow = $derived(store.workflows.find((w) => w.id === form.workflow));
  const extraVars = $derived(workflow ? Object.keys(workflow.defaults || {}).filter((k) => !workflow.vars.includes(k)) : []);
  const known = $derived(new Map(store.refs.map((r) => [r.id, r])));
  const stale = $derived((preview || previewError) && previewFor !== promptInputs(requestBody()));
  const job = $derived(store.job);
  const running = $derived(job.state === "running");
  const maxCount = $derived(store.info.max_count);
  const locked = $derived(store.workflows.filter((w) => w.engine === form.engine && !usable(w)));
  // „Automatisch“ waehlt nach der Zahl der Referenzen, ohne den VRAM zu pruefen. Gesperrtes hier abfangen.
  const lockedReason = $derived.by(() => {
    const n = form.refs.length;
    const hits = workflow ? [workflow] : store.workflows.filter((w) => w.engine === form.engine && w.mode === "generate" && w.refs.min <= n && n <= w.refs.max);
    return hits.length && !hits.some(usable) ? `${hits[0].id}: ${hits[0].reason || "nicht verfügbar"}` : "";
  });
  const needsPose = $derived(!!workflow?.needs?.includes("pose_map"));
  const poseSource = $derived(needsPose && !form.test ? form.poseSource : null);
  const sizeIgnored = $derived(!!workflow && workflow.size_from !== "format");
  // Groesste Kantenlaenge (Manifest max_edge, z. B. Krea 2 Raw): gewaehlter Workflow, sonst der automatisch passende.
  const maxEdge = $derived.by(() => {
    const n = form.refs.length;
    const w = workflow || store.workflows.find((x) => x.engine === form.engine && x.mode === "generate" && x.refs.min <= n && n <= x.refs.max);
    return w?.size_from === "format" ? (w.max_edge ?? null) : null;
  });
  const sizeProblem = $derived(form.quality === "custom" && !sizeIgnored ? checkSize(form.width, form.height, store.formats.limits, expert) : null);
  const blocked = $derived(sizeProblem?.tone === "bad" || !!lockedReason);

  // Testmodus: Modelle, die zur Zahl der Referenzen passen
  let candidates = $state.raw([]);
  let candidateError = $state("");
  $effect(() => {
    if (!form.test) return;
    const n = form.refs.length;
    api("/api/test/candidates?refs=" + n).then((c) => {
      candidates = c;
      candidateError = "";
      const ok = new Set(c.filter((x) => x.usable).map((x) => x.id));
      form.testPick = form.testPick.filter((id) => ok.has(id));
    }).catch((e) => (candidateError = e.message));
  });
  const usableCandidates = $derived(candidates.filter((c) => c.usable));
  const testLabel = $derived(`Testauftrag mit ${form.testPick.length} ${form.testPick.length === 1 ? "Modell" : "Modellen"}`);
  const counts = $derived(Array.from({ length: maxCount }, (_, i) => [i + 1, String(i + 1)]));

  /** Nur was Prompt oder Workflow beeinflusst, macht die Vorschau ungueltig. */
  function promptInputs({ count, seed, project, name, vars, ...rest }) {
    return JSON.stringify(rest);
  }
  function setWorkflow(id) {
    form.workflow = id;
    form.loras = [];
    form.poseSource = null;
    const w = store.workflows.find((x) => x.id === id);
    if (w && w.engine in store.info.engines) form.engine = w.engine;
    form.vars = w ? { ...Object.fromEntries(w.vars.map((v) => [v, w.defaults?.[v] ?? ""])), ...w.defaults } : {};
  }
  function setEngine(e) {
    form.engine = e;
    setWorkflow("");
  }
  function move(i, by) {
    const [r] = form.refs.splice(i, 1);
    form.refs.splice(i + by, 0, r);
  }
  async function showPreview() {
    const body = requestBody();
    const run = ++previewRun;
    previewOpen = true;
    previewing = true;
    previewError = "";
    preview = null;
    let result = null;
    let problem = "";
    try {
      result = await post("/api/preview", body);
    } catch (e) {
      problem = e.message;
    }
    if (run !== previewRun) return; // inzwischen geschlossen oder neu angefordert
    preview = result;
    previewError = problem;
    previewFor = promptInputs(body);
    previewing = false;
    requestAnimationFrame(() => previewBox?.scrollIntoView({ block: "nearest" }));
  }
  function closePreview() {
    previewRun++;
    previewing = false;
    preview = null;
    previewError = "";
  }
  const direct = $derived(startsNow());
  const full = $derived(store.queue.queued.length >= store.queue.max);
  /** Beide Knoepfe legen genau einen Auftrag an; nur „Erzeugen“ springt danach zum Fortschritt. */
  async function start() {
    const result = await generate();
    await tick();
    if (result === "running") {
      const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
      jobBox?.scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" });
    }
  }
  const mainLabel = $derived(
    running ? "Auftrag läuft …" : !direct ? (store.queue.paused ? "Warteschlange pausiert" : "Aufträge warten")
      : form.test ? testLabel : form.count === 1 ? "1 Bild erzeugen" : `${form.count} Bilder erzeugen`
  );
</script>

{#snippet option(w)}
  <option value={w.id} disabled={!usable(w)}>{w.id} ({w.refs.max} Ref., {w.mode}{w.experimental ? ", experimentell" : ""}{usable(w) ? "" : `, ab ${w.min_vram_gb} GB VRAM`})</option>
{/snippet}

<div class="mx-auto flex max-w-[88rem] flex-col gap-6">
  <header>
    <h1 class="text-3xl font-semibold tracking-tight">Erzeugen</h1>
    <p class="text-muted">Referenzen und Szene wählen, prüfen, erzeugen. Nichts wird automatisch freigegeben.</p>
  </header>

  <div class="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_400px]">
    <!-- Linke Spalte: Referenzen, Szene, Vorschau -->
    <div class="flex min-w-0 flex-col gap-6">
      <Card class="flex flex-col gap-4 p-5">
        <div class="flex flex-wrap items-baseline justify-between gap-2">
          <h2 class="text-[15px] font-semibold">Referenzen</h2>
          {#if form.refs.length}<span class="text-[12.5px] text-muted">Die Reihenfolge bestimmt Bild 1, 2, …</span>{/if}
        </div>
        <div class="grid gap-3 sm:grid-cols-[repeat(auto-fill,minmax(250px,1fr))]">
          {#each form.refs as r, i (r.id)}
            {@const ref = known.get(r.id)}
            <article class="flex animate-[rise_220ms_var(--ease-out-soft)] flex-col overflow-hidden rounded-2xl border border-line bg-bg/40">
              <div class="relative h-48 bg-mat">
                {#if ref}<img src={refImage(r.id)} alt="" class="size-full object-contain" />{/if}
                <span class="absolute top-2.5 left-2.5 grid size-7 place-items-center rounded-full bg-accent text-[13px] font-bold text-on-accent shadow">{i + 1}</span>
              </div>
              <div class="flex flex-col gap-2.5 p-3">
                <div class="flex items-center gap-0.5">
                  <b class="min-w-0 flex-1 truncate font-medium" title={r.name}>{r.name}</b>
                  <Button size="sm" variant="ghost" class="!size-8 !p-0" aria-label="{r.name} nach vorn" title="Nach vorn" disabled={i === 0} onclick={() => move(i, -1)}><Icon name="left" size={16} /></Button>
                  <Button size="sm" variant="ghost" class="!size-8 !p-0" aria-label="{r.name} nach hinten" title="Nach hinten" disabled={i === form.refs.length - 1} onclick={() => move(i, 1)}><Icon name="right" size={16} /></Button>
                  <Button size="sm" variant="ghost" class="!size-8 !p-0 hover:!text-bad" aria-label="{r.name} aus der Szene entfernen" title="Entfernen" onclick={() => form.refs.splice(i, 1)}><Icon name="x" size={16} /></Button>
                </div>
                <div class="grid grid-cols-2 gap-2">
                  <Field label="Rolle"><Select bind:value={r.role}>{#each store.info.roles as role}<option value={role}>{roleLabel(role)}</option>{/each}</Select></Field>
                  <Field label="Name (optional)"><Input bind:value={r.label} /></Field>
                </div>
                {#if !ref}<Note tone="bad">Datei nicht mehr vorhanden, vielleicht verschoben. Bitte entfernen und neu auswählen.</Note>{/if}
              </div>
            </article>
          {/each}
          <button type="button" class="flex min-h-36 flex-col items-center justify-center gap-1.5 rounded-2xl border border-dashed border-line-strong p-4 text-center text-muted transition-[background-color,border-color,color] duration-150 hover:border-accent hover:bg-accent-soft hover:text-fg" onclick={() => (picking = true)}>
            <Icon name="plus" size={22} />
            <b class="font-medium text-fg">{form.refs.length ? "Weitere Referenz" : "Referenz auswählen"}</b>
            {#if !form.refs.length}<span class="text-[12.5px]">Ohne Referenz entsteht das Bild nur aus dem Text.</span>{/if}
          </button>
        </div>
      </Card>

      {#if needsPose && !form.test}
        <Card class="flex flex-col gap-4 p-5" aria-labelledby="pose-h">
          <h2 id="pose-h" class="text-[15px] font-semibold">Pose-Quelle</h2>
          {#if poseSource}
            <article class="flex max-w-md gap-4">
              <div class="relative size-28 flex-none overflow-hidden rounded-xl bg-mat"><img src={refImage(poseSource.id)} alt="" class="size-full object-contain" /><span class="absolute top-1.5 left-1.5 grid size-6 place-items-center rounded-full bg-accent text-xs font-bold text-on-accent">1</span></div>
              <div class="flex min-w-0 flex-col gap-2">
                <b class="truncate font-medium" title={poseSource.name}>{poseSource.name}</b>
                <p class="text-[12.5px] text-muted">Foto mit einer sichtbaren Person. Das Studio erzeugt daraus beim Start die Pose-Map (Workflow pose.extract.1) und nutzt sie als Bild 1. Die Referenz oben ist Bild 2.</p>
                <div class="flex gap-2"><Button size="sm" onclick={() => (pickingPose = true)}>Anderes Foto</Button><Button size="sm" variant="ghost" onclick={() => (form.poseSource = null)}>Entfernen</Button></div>
              </div>
            </article>
          {:else}
            <button type="button" class="flex flex-col items-center gap-1.5 rounded-2xl border border-dashed border-line-strong p-5 text-center text-muted transition-colors duration-150 hover:border-accent hover:bg-accent-soft hover:text-fg" onclick={() => (pickingPose = true)}>
              <Icon name="plus" size={22} />
              <b class="font-medium text-fg">Foto als Pose-Quelle wählen</b>
              <span class="text-[12.5px]">Alternativ: fertige Pose-Map als Bild 1 und Person als Bild 2 oben auswählen.</span>
            </button>
          {/if}
        </Card>
      {/if}

      <Card class="flex flex-col gap-4 p-5">
        <h2 class="text-[15px] font-semibold"><label for="scene">Szene</label></h2>
        <Textarea id="scene" rows="7" bind:value={form.scene} placeholder="Beschreibe die Szene. Englisch funktioniert am besten." />
        <SceneTools />
        <div class="grid gap-x-6 sm:grid-cols-2">
          <Checkbox bind:checked={form.single} label="Nur referenzierte Personen" hint="Keine weiteren Personen im Bild" />
          <Checkbox bind:checked={form.realism} label="Realismus-Modus" hint="Hängt den Anti-Filter-Text an" />
          <Checkbox bind:checked={form.raw} label="Prompt unverändert" hint="Zum Beispiel für Kamera-LoRAs" />
          <Checkbox bind:checked={form.nsfw} label="Erwachsenen-Inhalt (NSFW)" hint="Nur mit erfundenen Erwachsenen: Karte mit Alter ab 18 und Herkunft „Erfundene Figur“. Mit Fotos realer Personen und mit Kinder-/Jugend-Karten nie. Auch Stichwörter im Text werden geprüft." />
        </div>
      </Card>

      {#if preview || previewError || previewing}
        <div bind:this={previewBox} aria-live="polite"><Card class="flex flex-col gap-3 p-5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <h2 class="text-[15px] font-semibold">Prompt-Vorschau</h2>
            <div class="flex items-center gap-1">
              {#if stale}<Badge tone="warn"><Icon name="alert" size={12} />Eingaben geändert, Vorschau veraltet</Badge>{/if}
              <Button size="sm" variant="ghost" aria-expanded={previewOpen} aria-controls="prompt-preview" onclick={() => (previewOpen = !previewOpen)}><Icon name={previewOpen ? "up" : "down"} size={16} />{previewOpen ? "Einklappen" : "Ausklappen"}</Button>
              <Button size="sm" variant="ghost" class="!size-8 !p-0" aria-label="Prompt-Vorschau schließen" title="Schließen" onclick={closePreview}><Icon name="x" size={16} /></Button>
            </div>
          </div>
          <div class="flex flex-col gap-3" id="prompt-preview" hidden={!previewOpen}>
            {#if previewing}
              <p class="text-muted">Wird erstellt …</p>
            {:else if previewError}
              <Note tone="bad">{previewError}</Note>
            {:else}
              <div class="max-w-[78ch] rounded-xl bg-bg p-3.5 text-[13.5px] [overflow-wrap:anywhere] whitespace-pre-wrap transition-opacity {stale ? 'opacity-55' : ''}">{preview.prompt}</div>
              <p class="text-[12.5px] text-muted">
                Workflow <span class="font-mono">{preview.workflow}</span>, {preview.n_refs_needed} Referenz(en),
                {preview.size[0] ? `${preview.size[0]} × ${preview.size[1]} px` : "Größe folgt der ersten Referenz"}
              </p>
              {#if !stale && preview.n_refs_needed !== form.refs.length + (poseSource ? 1 : 0)}
                <Note tone="warn">Dieser Workflow braucht genau {preview.n_refs_needed} Referenz(en), ausgewählt: {form.refs.length + (poseSource ? 1 : 0)}{poseSource ? " (inkl. Pose-Quelle)" : ""}.</Note>
              {/if}
              {#each preview.warnings as w}<Note tone="warn">{w}</Note>{/each}
              {#each preview.tips as t}<Note>{t}</Note>{/each}
            {/if}
          </div>
        </Card></div>
      {/if}
    </div>

    <!-- Rechte Spalte: Einstellungen und Start -->
    <aside class="flex flex-col gap-4 rounded-2xl border border-line bg-surface/90 p-5 shadow-glow xl:sticky xl:top-6 xl:max-h-[calc(100dvh-3rem)] xl:overflow-y-auto">
      <h2 class="text-[15px] font-semibold">Einstellungen</h2>
      <Field label="Engine">
        <Select value={form.engine} onchange={(e) => setEngine(e.currentTarget.value)}>
          {#each Object.entries(store.info.engines) as [k, v]}<option value={k}>{v}</option>{/each}
        </Select>
      </Field>
      <Field label="Workflow">
        <Select value={form.workflow} onchange={(e) => setWorkflow(e.currentTarget.value)}>
          <option value="">Automatisch (nach Anzahl der Referenzen)</option>
          {#each groups as [engine, list] (engine)}
            {#if expert}
              <optgroup label={engine}>{#each list as w (w.id)}{@render option(w)}{/each}</optgroup>
            {:else}
              {#each list as w (w.id)}{@render option(w)}{/each}
            {/if}
          {/each}
        </Select>
      </Field>
      {#if lockedReason}<Note tone="bad">{lockedReason}</Note>{/if}
      {#if locked.length}
        <details>
          <summary class="cursor-pointer py-1 text-[13px] text-muted hover:text-accent">{locked.length === 1 ? "1 Workflow gesperrt" : `${locked.length} Workflows gesperrt`}</summary>
          <dl class="mt-2 grid grid-cols-[minmax(96px,34%)_minmax(0,1fr)] gap-x-3 gap-y-1.5 text-[12.5px]">{#each locked as w (w.id)}<dt class="font-mono text-muted">{w.id}</dt><dd class="[overflow-wrap:anywhere]">{w.reason}</dd>{/each}</dl>
        </details>
      {/if}
      {#if workflow}
        {#if workflow.experimental}<Badge tone="warn" class="self-start"><Icon name="alert" size={12} />{workflow.tested ? `Experimentell, getestet ${workflow.tested}` : "Experimentell, noch ungetestet"}</Badge>{/if}
        <p class="text-[12.5px] text-muted">{workflow.description}</p>
        {#each workflow.vars as v (v)}
          <VarField name={v} ui={workflow.var_ui?.[v]} vars={form.vars} />
        {/each}
        {#each extraVars as v (v)}
          <VarField name={v} ui={workflow.var_ui?.[v]} fallback={workflow.defaults[v]} vars={form.vars} />
        {/each}
        {#if workflow.lora_slot}<LoraPicker workflowId={workflow.id} />{/if}
      {/if}

      <Checkbox bind:checked={form.test} label="Testmodus: mehrere Modelle" hint="Derselbe Auftrag mit allen gewählten Modellen, gleicher Seed, ein Bild je Modell. Zählt als ein Auftrag, mehrere Testaufträge werden nach Modell sortiert." />
      {#if form.test}
        <div class="flex max-h-64 flex-col gap-1.5 overflow-y-auto rounded-xl border border-line bg-bg/40 p-3">
          {#if candidateError}<Note tone="bad">{candidateError}</Note>{/if}
          <div class="flex gap-1">
            <Button size="sm" variant="ghost" onclick={() => (form.testPick = usableCandidates.map((c) => c.id))}>Alle verwendbaren</Button>
            <Button size="sm" variant="ghost" onclick={() => (form.testPick = [])}>Keins</Button>
          </div>
          {#each usableCandidates as c (c.id)}
            <Checkbox label={c.id} hint="{c.label}{c.experimental ? ', experimentell' : ''}{c.tested ? '' : ', ungetestet'}" class="py-0.5 [&_span]:font-mono [&_span]:text-[13px] [&_small]:font-sans"
              checked={form.testPick.includes(c.id)}
              onchange={(e) => (form.testPick = e.currentTarget.checked ? [...form.testPick, c.id] : form.testPick.filter((x) => x !== c.id))} />
          {:else}
            <p class="text-[12.5px] text-muted">Zu {form.refs.length} Referenz(en) passt kein verwendbares Modell.</p>
          {/each}
          {#if candidates.length > usableCandidates.length}
            <details>
              <summary class="cursor-pointer py-1 text-[12.5px] text-muted hover:text-accent">{candidates.length - usableCandidates.length} nicht verwendbar</summary>
              <dl class="mt-2 grid grid-cols-[minmax(96px,34%)_minmax(0,1fr)] gap-x-3 gap-y-1.5 text-[12.5px]">{#each candidates.filter((c) => !c.usable) as c (c.id)}<dt class="font-mono text-muted">{c.id}</dt><dd class="[overflow-wrap:anywhere]">{c.reason}</dd>{/each}</dl>
            </details>
          {/if}
          {#if form.testPick.length}<p class="text-[12.5px] text-muted">Pro Modell bis zu ca. 5 Minuten. Ergebnisse tauchen einzeln in der Galerie auf; trage Erkenntnisse in docs/knowledge/modelltests.md ein.</p>{/if}
        </div>
      {/if}

      <SizePicker problem={sizeProblem} fromReference={sizeIgnored} maxEdge={maxEdge} />

      {#if maxCount <= 4}
        <Segmented label="Anzahl Bilder" value={form.count} onchange={(v) => (form.count = v)} options={counts} />
      {:else}
        <Field label="Anzahl Bilder (1 bis {maxCount})">
          <Input type="number" min="1" max={maxCount} step="1" value={form.count}
            onchange={(e) => {
              form.count = Math.min(maxCount, Math.max(1, Math.round(Number(e.currentTarget.value) || 1)));
              e.currentTarget.value = form.count;
            }} />
        </Field>
      {/if}
      <Field label="Seed (leer = zufällig)"><Input type="number" class="font-mono" step="1" min="0" bind:value={form.seed} /></Field>
      <div class="grid grid-cols-2 gap-3">
        <Field label="Projekt"><Input bind:value={form.project} /></Field>
        <Field label="Name"><Input bind:value={form.name} /></Field>
      </div>

      <!-- Aktionen: am Handy fest ueber der unteren Leiste -->
      <div class="sticky bottom-0 z-10 -mx-5 -mb-5 grid grid-cols-[auto_1fr] gap-2 border-t border-line bg-surface/95 p-4 backdrop-blur max-md:fixed max-md:inset-x-0 max-md:mx-0 max-md:mb-0 max-md:bottom-[calc(4.2rem+env(safe-area-inset-bottom))] max-md:rounded-t-2xl">
        <Button class="order-last" disabled={previewing || sizeProblem?.tone === "bad"} onclick={showPreview}>Prompt-Vorschau</Button>
        <Button class="order-last" variant={direct ? "secondary" : "primary"} disabled={store.starting || blocked || (!direct && full)} onclick={generate}>In Warteschlange legen</Button>
        <Button class="col-span-2 !h-11" variant={direct ? "primary" : "secondary"} disabled={!direct || store.starting || blocked} onclick={start}>{mainLabel}</Button>
      </div>

      {#if store.queue.queued.length || store.queue.paused}
        <Note tone={store.queue.paused || full ? "warn" : ""}>
          {full ? "Die Warteschlange ist voll" : "In der Warteschlange"}: {store.queue.queued.length} von {store.queue.max}.
          {#if store.queue.paused}Sie ist pausiert, neue Aufträge starten erst nach dem Fortsetzen.{/if}
          <a class="underline" href="#/warteschlange">Ansehen</a>
        </Note>
      {/if}
      {#if !store.info.comfy.ok}<Note tone="warn">ComfyUI ist nicht erreichbar. Du kannst es unter <a class="underline" href="#/system">System</a> starten. Die Vorschau funktioniert trotzdem.</Note>{/if}
      <p class="text-[12.5px] leading-snug text-muted">Ein Klick legt genau einen Auftrag an. Läuft und wartet nichts, startet er auch über „In Warteschlange legen“ sofort, außer sie ist pausiert. Deine Eingaben bleiben für den nächsten Auftrag stehen. Nichts wird automatisch wiederholt oder freigegeben.{expert ? " Der Experten-Modus ist an." : ""}</p>
    </aside>
  </div>

  {#if job.state !== "idle"}<div class="scroll-mt-6 max-md:pb-32" bind:this={jobBox}><JobPanel /></div>{/if}
</div>

{#if picking}<RefPicker onclose={() => (picking = false)} />{/if}
{#if pickingPose}<RefPicker pose onclose={() => (pickingPose = false)} />{/if}
