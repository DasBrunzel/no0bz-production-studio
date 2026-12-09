<script>
  import { onMount } from "svelte";
  import { SvelteSet } from "svelte/reactivity";
  import { duration, images } from "@lib/labels.js";
  import { store, galleryFilter, queueAction, setQueueOpen } from "@lib/store.svelte.js";
  import { ask, toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import JobPanel from "../generate/JobPanel.svelte";

  const STATES = {
    done: { icon: "check", tone: "ok", label: "fertig" },
    error: { icon: "alert", tone: "bad", label: "fehlgeschlagen" },
    cancelled: { icon: "minus", tone: "", label: "abgebrochen" },
  };
  const q = $derived(store.queue);
  const history = $derived([...q.history].reverse()); // neueste zuerst
  const running = $derived(store.job.state === "running");
  const marked = new SvelteSet();
  // Markierungen verschwundener Auftraege (gestartet, entfernt) fallen weg
  $effect(() => {
    const ids = new Set(q.queued.map((j) => j.id));
    for (const id of [...marked]) if (!ids.has(id)) marked.delete(id);
  });
  function toggleAll() {
    if (marked.size === q.queued.length) marked.clear();
    else for (const j of q.queued) marked.add(j.id);
  }
  async function removeMarked() {
    const ids = [...marked];
    const ok = await ask({
      title: ids.length === 1 ? "Markierten Auftrag entfernen?" : `${ids.length} markierte Aufträge entfernen?`,
      text: "Die Aufträge werden nicht ausgeführt, ihre Einstellungen gehen verloren. Der laufende Auftrag läuft weiter.",
      confirm: "Entfernen",
      danger: true,
    });
    if (ok && (await queueAction("remove-many", { ids }))) {
      marked.clear();
      toast("Markierte Aufträge entfernt.");
    }
  }
  async function cancelAll() {
    const ok = await ask({
      title: "Alle Aufträge abbrechen?",
      text: `Alle ${q.queued.length} wartenden Aufträge werden entfernt${running ? " und der laufende Auftrag wird abgebrochen. Fertige Bilder bleiben erhalten" : ""}. Das lässt sich nicht rückgängig machen.`,
      confirm: "Alle abbrechen",
      cancel: "Nichts abbrechen",
      danger: true,
    });
    if (ok && (await queueAction("cancel-all"))) {
      marked.clear();
      toast("Alle Aufträge abgebrochen.");
    }
  }

  onMount(() => {
    setQueueOpen(true);
    return () => setQueueOpen(false);
  });

  function details(s) {
    const engine = store.info.engines[s.engine]?.replace(/ \(.*/, "") || s.engine;
    return [images(s.count), s.format, s.refs != null && `${s.refs} ${s.refs === 1 ? "Referenz" : "Referenzen"}`, engine, s.project && `Projekt ${s.project}`]
      .filter(Boolean).join(", ");
  }

  async function togglePause() {
    const paused = !q.paused;
    if (await queueAction("pause", { paused })) toast(paused ? "Warteschlange pausiert." : "Warteschlange läuft weiter.");
  }
  async function remove(job) {
    const ok = await ask({
      title: `„${job.summary.name}“ entfernen?`,
      text: "Der Auftrag wird nicht ausgeführt. Seine Einstellungen gehen verloren.",
      confirm: "Entfernen",
      danger: true,
    });
    if (ok && (await queueAction("remove", { id: job.id }))) toast("Auftrag entfernt.");
  }
  async function clear() {
    const ok = await ask({
      title: "Warteschlange leeren?",
      text: "Alle wartenden Aufträge werden entfernt, ihre Einstellungen gehen verloren. Der laufende Auftrag läuft weiter.",
      confirm: "Alle entfernen",
      danger: true,
    });
    if (ok && (await queueAction("clear"))) toast("Warteschlange geleert.");
  }
  const move = (job, position) => queueAction("move", { id: job.id, position });
  function showResults(s) {
    Object.assign(galleryFilter, { status: "", engine: "", project: s.project || "" });
  }
  const mono = "font-mono text-[12.5px]";
  const row = "flex items-center gap-4 border-t border-line py-4 last:border-b max-md:flex-wrap";
</script>

<div class="mx-auto flex max-w-[75rem] flex-col gap-8">
  <header class="flex flex-wrap items-end justify-between gap-3">
    <div>
      <h1 class="text-3xl font-semibold tracking-tight">Warteschlange</h1>
      <p class="text-muted tabular-nums">{q.queued.length} von {q.max} Plätzen belegt</p>
    </div>
    <div class="flex flex-wrap gap-2">
      <Button variant={q.paused ? "primary" : "secondary"} disabled={store.queueBusy} onclick={togglePause}>
        <Icon name={q.paused ? "play" : "pause"} size={16} />{q.paused ? "Fortsetzen" : "Pausieren"}
      </Button>
      <Button disabled={store.queueBusy || !q.queued.length} onclick={clear}><Icon name="trash" size={16} />Leeren</Button>
      <Button disabled={store.queueBusy || (!q.queued.length && !running)} onclick={cancelAll}><Icon name="stop" size={16} />Alle abbrechen</Button>
    </div>
  </header>

  {#if q.paused}
    <Note tone="warn">
      {running ? "Pausiert: Der laufende Auftrag läuft zu Ende, danach startet kein weiterer." : "Pausiert: Es startet kein Auftrag, bis du fortsetzt."}
    </Note>
  {/if}
  {#if !store.info.comfy.ok && q.queued.length}
    <Note tone="warn">ComfyUI ist nicht erreichbar. Startet jetzt ein Auftrag, schlägt er fehl und der nächste folgt. <a class="underline" href="#/system">ComfyUI starten</a></Note>
  {/if}

  {#if running}<JobPanel />{/if}

  <section class="flex flex-col gap-3">
    <div class="flex flex-wrap items-center gap-2">
      <h2 class="mr-auto text-lg font-semibold tracking-tight">Als Nächstes</h2>
      {#if q.queued.length}
        <Button variant="ghost" size="sm" onclick={toggleAll}>{marked.size === q.queued.length ? "Auswahl aufheben" : "Alle markieren"}</Button>
        <Button size="sm" disabled={!marked.size || store.queueBusy} onclick={removeMarked}><Icon name="x" size={16} />{marked.size ? `${marked.size} markierte entfernen` : "Markierte entfernen"}</Button>
      {/if}
    </div>
    {#if q.queued.length}
      <ol class="m-0 list-none p-0">
        {#each q.queued as job, i (job.id)}
          <li class={row}>
            <input type="checkbox" class="size-[18px] flex-none cursor-pointer accent-accent" aria-label="{job.summary.name} markieren" checked={marked.has(job.id)} onchange={(e) => (e.currentTarget.checked ? marked.add(job.id) : marked.delete(job.id))} />
            <span class="w-6 flex-none text-right text-lg font-semibold text-muted tabular-nums max-md:self-start">{i + 1}</span>
            <div class="flex min-w-0 flex-1 flex-col gap-0.5 [overflow-wrap:anywhere] max-md:basis-[calc(100%-5rem)]">
              <b class="font-semibold">{job.summary.name}</b>
              <p class="line-clamp-2 max-w-[90ch]" title={job.summary.scene}>{job.summary.scene}</p>
              <p class="text-[12.5px] text-muted">{details(job.summary)} <span class={mono}>{job.summary.workflow}</span></p>
              {#if job.summary.items}<p class="text-[12.5px] text-muted">Testauftrag zählt als ein Auftrag. Reihenfolge nach Modell: <span class={mono}>{job.summary.items.join(", ")}</span></p>{/if}
            </div>
            <div class="flex flex-none max-md:ml-auto">
              <Button variant="ghost" size="icon" class="size-9" aria-label="{job.summary.name} als Nächstes" title="Als Nächstes" disabled={i === 0 || store.queueBusy} onclick={() => move(job, 1)}><Icon name="first" size={16} /></Button>
              <Button variant="ghost" size="icon" class="size-9" aria-label="{job.summary.name} nach oben" title="Nach oben" disabled={i === 0 || store.queueBusy} onclick={() => move(job, i)}><Icon name="up" size={16} /></Button>
              <Button variant="ghost" size="icon" class="size-9" aria-label="{job.summary.name} nach unten" title="Nach unten" disabled={i === q.queued.length - 1 || store.queueBusy} onclick={() => move(job, i + 2)}><Icon name="down" size={16} /></Button>
              <Button variant="ghost" size="icon" class="size-9" aria-label="{job.summary.name} entfernen" title="Entfernen" disabled={store.queueBusy} onclick={() => remove(job)}><Icon name="x" size={16} /></Button>
            </div>
          </li>
        {/each}
      </ol>
    {:else}
      <p class="text-muted">Kein Auftrag wartet. Unter <a class="text-fg underline" href="#/erzeugen">Erzeugen</a> legst du neue an.</p>
    {/if}
  </section>

  <section class="flex flex-col gap-3">
    <h2 class="text-lg font-semibold tracking-tight">Verlauf</h2>
    {#if history.length}
      <ul class="m-0 list-none p-0">
        {#each history as job (job.id)}
          <li class={row}>
            <div class="flex min-w-0 flex-1 flex-col gap-0.5 [overflow-wrap:anywhere]">
              <div class="flex flex-wrap items-center gap-x-3"><b class="font-semibold">{job.summary.name}</b><Mark {...STATES[job.state] || { icon: "pending", label: job.state }} /></div>
              <p class="line-clamp-2 max-w-[90ch]" title={job.summary.scene}>{job.summary.scene}</p>
              <p class="text-[12.5px] text-muted">{job.n_results} von {images(job.summary.count)} erzeugt, {duration(job.elapsed)} <span class={mono}>{job.summary.workflow}</span></p>
              {#if job.error}<Note tone="bad">{job.error}</Note>{/if}
              {#if job.item_log?.length}
                <ul class="m-0 mt-1 list-none p-0 text-[13px] text-muted">{#each job.item_log as it}<li class="py-px"><span class={mono}>{it.workflow}</span>: {it.state === "done" ? "fertig" : it.state === "cancelled" ? "abgebrochen" : "Fehler"}, {duration(it.elapsed)}{it.error ? ` (${it.error})` : ""}</li>{/each}</ul>
              {/if}
            </div>
            {#if job.n_results}<Button variant="ghost" size="sm" href="#/galerie" onclick={() => showResults(job.summary)}>Projekt in der Galerie</Button>{/if}
          </li>
        {/each}
      </ul>
      <p class="text-[12.5px] text-muted">Die letzten 30 Aufträge seit dem Start des Studios.</p>
    {:else}
      <p class="text-muted">Seit dem Start des Studios ist noch kein Auftrag beendet.</p>
    {/if}
  </section>
</div>
