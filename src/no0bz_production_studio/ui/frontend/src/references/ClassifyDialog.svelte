<script>
  // Vorschlaege fuer Kategorie und Gruppe pruefen. Nichts wird ohne Haken und Klick uebernommen.
  import { post, refImage } from "@lib/api.js";
  import { uniq } from "@lib/labels.js";
  import { store, categories, picked, reloadLibrary, renameRefs } from "@lib/store.svelte.js";
  import { ask, toast } from "@lib/ui.svelte.js";
  import Button from "../ui/Button.svelte";
  import Checkbox from "../ui/Checkbox.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Progress from "../ui/Progress.svelte";
  import Select from "../ui/Select.svelte";
  import ModelSetup from "../system/ModelSetup.svelte";

  const DETECT = 8; // kleine Pakete (erlaubt sind 80): Fortschritt sichtbar, jederzeit anzuhalten
  const APPLY = 100; // das Backend nimmt hoechstens 200

  let { refs, onclose } = $props();
  // Die Liste gilt so, wie sie beim Oeffnen war.
  // svelte-ignore state_referenced_locally
  let rows = $state(refs.map((r) => ({
    id: r.id, name: r.name, label: r.label,
    was: { category: r.category, group: r.group || "" },
    category: r.category, group: r.group || "",
    movable: r.id.split("/").length === 3, // <Index>/<Ordner>/<Datei>
    suggestions: [], faces: 0, state: "open", error: "", take: false,
  })));
  let phase = $state("setup"); // setup | detecting | review | applying
  let useGroup = $state(true);
  let useCategory = $state(false);
  let stopped = false;
  let closed = false;

  const checked = $derived(rows.filter((r) => r.state !== "open").length);
  const changed = $derived(rows.filter((r) => r.state === "ready" && changes(r)));
  const chosen = $derived(changed.filter((r) => r.take));
  const groups = $derived(uniq([...store.refs.map((r) => r.group), ...rows.map((r) => r.group)]));

  $effect(() => () => (closed = true));

  /** Was bei dieser Zeile tatsaechlich geaendert wuerde; null = nichts. */
  function changes(r) {
    const out = {};
    if (useGroup && r.group.trim() !== r.was.group) out.group = r.group.trim();
    if (useCategory && r.movable && r.category !== r.was.category) out.category = r.category;
    return Object.keys(out).length ? out : null;
  }
  function describe(c) {
    const parts = [];
    if (c.category) parts.push(`wird nach „${c.category}“ verschoben`);
    if ("group" in c) parts.push(c.group ? `Gruppe „${c.group}“` : "Gruppe wird entfernt");
    return parts.join(", ");
  }
  function pick(r, s) {
    r.category = s.category;
    // Ein Vorschlag ohne Gruppe soll keine vorhandene Gruppe loeschen.
    if (s.group) r.group = s.group;
  }

  async function detect() {
    if (closed) return; // waehrend der Einrichtung geschlossen
    phase = "detecting";
    stopped = false;
    for (;;) {
      const batch = rows.filter((r) => r.state === "open").slice(0, DETECT);
      if (!batch.length || stopped || closed) break;
      try {
        const found = new Map((await post("/api/classify", { ids: batch.map((r) => r.id) })).map((x) => [x.id, x]));
        for (const r of batch) {
          const x = found.get(r.id);
          if (!x?.top) {
            Object.assign(r, { state: "failed", error: x?.error || "Kein Ergebnis erhalten." });
            continue;
          }
          Object.assign(r, { state: "ready", suggestions: x.suggestions, faces: x.faces || 0 });
          pick(r, x.top);
        }
      } catch (e) {
        for (const r of batch) Object.assign(r, { state: "failed", error: e.message });
      }
    }
    phase = "review";
  }

  async function apply(e) {
    e.preventDefault();
    const todo = chosen.map((row) => ({ row, change: changes(row) }));
    const moves = todo.filter((t) => t.change.category).length;
    if (moves) {
      const jobs = store.job.state === "running" || store.queue.queued.length > 0;
      const ok = await ask({
        title: moves === 1 ? "1 Bild verschieben?" : `${moves} Bilder verschieben?`,
        text: "Die Bilder wandern samt Begleitdateien in den Ordner ihrer neuen Kategorie. Nichts wird überschrieben." +
          (jobs ? " Achtung: Laufende oder wartende Aufträge, die diese Bilder benutzen, finden sie danach nicht mehr und schlagen fehl." : ""),
        confirm: "Verschieben und übernehmen",
        danger: jobs,
      });
      if (!ok) return;
    }
    phase = "applying";
    const moved = new Map();
    let done = 0;
    for (let i = 0; i < todo.length; i += APPLY) {
      const part = todo.slice(i, i + APPLY);
      try {
        const res = new Map((await post("/api/refs-apply", part.map((t) => ({ id: t.row.id, ...t.change })))).map((x) => [x.id, x]));
        for (const { row, change } of part) {
          const r = res.get(row.id);
          row.take = false;
          if (!r?.ok) {
            row.error = r?.error || "Keine Antwort für dieses Bild.";
            continue;
          }
          if (r.new_id !== row.id) moved.set(row.id, r.new_id);
          picked.delete(row.id);
          Object.assign(row, { id: r.new_id, state: "done", error: "", was: { ...row.was, ...change } });
          done++;
        }
      } catch (err) {
        for (const { row } of part) row.error = err.message;
      }
    }
    renameRefs(moved);
    await reloadLibrary();
    phase = "review";
    if (done) toast(done === 1 ? "1 Vorschlag übernommen." : `${done} Vorschläge übernommen.`);
    if (done < todo.length) toast(`${todo.length - done} von ${todo.length} nicht übernommen. Den Grund siehst du beim Bild.`, true);
  }

  async function close() {
    if (phase === "applying") return;
    if (chosen.length && !(await ask({
      title: "Ohne Übernehmen schließen?", text: "Deine Auswahl geht verloren, an den Bildern ändert sich nichts.",
      confirm: "Schließen", cancel: "Weiter prüfen", danger: true,
    }))) return;
    onclose();
  }
</script>

<Dialog wide label="Bilder erkennen" onclose={close}>
  <div class="mb-4 flex items-start justify-between gap-4">
    <div>
      <h2 class="text-lg font-semibold tracking-tight">Bilder erkennen</h2>
      <p class="text-[12.5px] text-muted">Vorschläge prüfen und bei Bedarf ändern. Übernommen wird nur, was du anhakst.</p>
    </div>
    <Button disabled={phase === "applying"} onclick={close}>Schließen</Button>
  </div>

  {#if phase === "setup"}
    <ModelSetup kind="classify" onready={detect} />
  {:else}
    {#if phase === "detecting" || checked < rows.length}
      <div class="flex min-h-10 items-center gap-3.5 tabular-nums">
        <span role="status">{checked} von {rows.length} geprüft</span>
        <Progress class="flex-1" max={rows.length} value={checked} />
        {#if phase === "detecting"}
          <Button variant="ghost" size="sm" onclick={() => (stopped = true)}>Anhalten</Button>
        {:else}
          <Button variant="ghost" size="sm" disabled={phase === "applying"} onclick={detect}>Weiter erkennen</Button>
        {/if}
      </div>
    {/if}

    <ul class="m-0 list-none p-0">
      {#each rows as r (r)}
        {#if r.state !== "open"}
          {@const c = r.state === "ready" ? changes(r) : null}
          <li class="grid grid-cols-[168px_minmax(0,1fr)] gap-[18px] border-t border-line py-[18px] max-md:grid-cols-[92px_minmax(0,1fr)] max-md:gap-3">
            <div class="h-[168px] overflow-hidden rounded-xl bg-mat max-md:h-[92px] {r.take && c ? 'ring-[3px] ring-accent' : ''}"><img loading="lazy" src={refImage(r.id)} alt="" class="size-full object-contain" /></div>
            <div class="flex min-w-0 flex-col gap-2.5 [overflow-wrap:anywhere]">
              <div>
                <b class="font-semibold">{r.name}</b>
                <p class="text-[12.5px] text-muted">{r.label}. Bisher: {r.was.category}{r.was.group ? `, Gruppe ${r.was.group}` : ", ohne Gruppe"}</p>
              </div>
              {#if r.state === "ready"}
                <div class="flex flex-wrap gap-1.5" role="group" aria-label="Vorschläge für {r.name}">
                  {#each r.suggestions as s}
                    <button type="button" class="min-h-8 cursor-pointer rounded-xl border border-line bg-raised px-2.5 py-1 text-left text-[13px] hover:bg-hover disabled:opacity-50 max-md:min-h-10" disabled={phase === "applying"} title="Diesen Vorschlag einsetzen" onclick={() => pick(r, s)}>
                      <b class="font-semibold">{s.label}</b> {Math.round(s.prob * 100)} % <span class="text-muted">{s.category}{s.group ? `, ${s.group}` : ""}</span>
                    </button>
                  {/each}
                </div>
                {#if r.faces}<p class="text-[12.5px] text-muted">{r.faces} {r.faces === 1 ? "Gesicht" : "Gesichter"} erkannt</p>{/if}
                <div class="grid grid-cols-[150px_minmax(0,260px)] gap-3 max-md:grid-cols-1">
                  <Field label="Kategorie">
                    <Select bind:value={r.category} disabled={!useCategory || !r.movable || phase === "applying"}>
                      {#each uniq([...categories(), r.was.category, r.category]) as k}<option value={k}>{k}</option>{/each}
                    </Select>
                  </Field>
                  <Field label="Gruppe">
                    <Input list="classify-groups" maxlength="60" disabled={!useGroup || phase === "applying"} bind:value={r.group} />
                  </Field>
                </div>
                {#if useCategory && !r.movable && r.category !== r.was.category}
                  <Note>Dieses Bild liegt nicht direkt in einem Kartenordner und lässt sich hier nicht verschieben.</Note>
                {/if}
                <Checkbox class="self-start" bind:checked={r.take} disabled={!c || phase === "applying"} label="Übernehmen" hint={c ? describe(c) : "Keine Änderung"} />
              {:else if r.state === "done"}
                <Mark icon="check" tone="ok" label="übernommen" />
              {/if}
              {#if r.error}<Note tone="bad">{r.error}</Note>{/if}
            </div>
          </li>
        {/if}
      {/each}
    </ul>
    <datalist id="classify-groups">{#each groups as g}<option value={g}></option>{/each}</datalist>

    <form class="sticky -bottom-px z-[2] -mx-6 -mb-5 flex flex-wrap items-center gap-2 border-t border-line bg-surface px-6 py-3 max-md:-mx-4 max-md:px-4" onsubmit={apply}>
      <div class="mr-auto flex flex-wrap gap-x-5">
        <Checkbox bind:checked={useGroup} disabled={phase === "applying"} label="Gruppe übernehmen" />
        <Checkbox bind:checked={useCategory} disabled={phase === "applying"} label="In Kategorie-Ordner verschieben" />
      </div>
      <Button variant="ghost" disabled={!changed.length || phase === "applying"}
        onclick={() => { const on = chosen.length < changed.length; changed.forEach((r) => (r.take = on)); }}>
        {changed.length && chosen.length === changed.length ? "Keine anhaken" : `Alle mit Änderung anhaken (${changed.length})`}
      </Button>
      <Button type="submit" variant="primary" disabled={!chosen.length || phase !== "review"}>
        {phase === "applying" ? "Wird übernommen …" : `Übernehmen (${chosen.length})`}
      </Button>
    </form>
  {/if}
</Dialog>
