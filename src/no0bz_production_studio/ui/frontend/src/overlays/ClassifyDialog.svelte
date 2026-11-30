<script>
  // Vorschlaege fuer Kategorie und Gruppe pruefen. Nichts wird ohne Haken und Klick uebernommen.
  import { post, refImage } from "../lib/api.js";
  import { CATEGORIES, uniq } from "../lib/labels.js";
  import { store, loadCategories, picked, reloadLibrary, renameRefs } from "../lib/store.svelte.js";
  import { ask, fail, toast } from "../lib/ui.svelte.js";
  import Dialog from "../components/Dialog.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import ModelSetup from "../components/ModelSetup.svelte";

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
  let categories = $state.raw(CATEGORIES);
  let phase = $state("setup"); // setup | detecting | review | applying
  let useGroup = $state(true);
  let useCategory = $state(false);
  let stopped = false;
  let closed = false;

  const checked = $derived(rows.filter((r) => r.state !== "open").length);
  const changed = $derived(rows.filter((r) => r.state === "ready" && changes(r)));
  const chosen = $derived(changed.filter((r) => r.take));
  const groups = $derived(uniq([...store.refs.map((r) => r.group), ...rows.map((r) => r.group)]));

  loadCategories().then((c) => (categories = c)).catch(fail);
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
  <div class="head">
    <div>
      <h2>Bilder erkennen</h2>
      <p class="muted small">Vorschläge prüfen und bei Bedarf ändern. Übernommen wird nur, was du anhakst.</p>
    </div>
    <button type="button" class="btn" disabled={phase === "applying"} onclick={close}>Schließen</button>
  </div>

  {#if phase === "setup"}
    <ModelSetup kind="classify" onready={detect} />
  {:else}
    {#if phase === "detecting" || checked < rows.length}
      <div class="progress">
        <span role="status">{checked} von {rows.length} geprüft</span>
        <progress max={rows.length} value={checked}></progress>
        {#if phase === "detecting"}
          <button type="button" class="btn quiet" onclick={() => (stopped = true)}>Anhalten</button>
        {:else}
          <button type="button" class="btn quiet" disabled={phase === "applying"} onclick={detect}>Weiter erkennen</button>
        {/if}
      </div>
    {/if}

    <ul>
      {#each rows as r (r)}
        {#if r.state !== "open"}
          {@const c = r.state === "ready" ? changes(r) : null}
          <li class:taken={r.take && c}>
            <div class="thumb"><img loading="lazy" src={refImage(r.id)} alt="" /></div>
            <div class="stack info">
              <div>
                <b>{r.name}</b>
                <p class="muted small">{r.label}. Bisher: {r.was.category}{r.was.group ? `, Gruppe ${r.was.group}` : ", ohne Gruppe"}</p>
              </div>
              {#if r.state === "ready"}
                <div class="chips" role="group" aria-label="Vorschläge für {r.name}">
                  {#each r.suggestions as s}
                    <button type="button" class="chip" disabled={phase === "applying"} title="Diesen Vorschlag einsetzen" onclick={() => pick(r, s)}>
                      <b>{s.label}</b> {Math.round(s.prob * 100)} % <span class="muted">{s.category}{s.group ? `, ${s.group}` : ""}</span>
                    </button>
                  {/each}
                </div>
                {#if r.faces}<p class="muted small">{r.faces} {r.faces === 1 ? "Gesicht" : "Gesichter"} erkannt</p>{/if}
                <div class="edit">
                  <label class="field"><span>Kategorie</span>
                    <select bind:value={r.category} disabled={!useCategory || !r.movable || phase === "applying"}>
                      {#each uniq([...categories, r.was.category, r.category]) as k}<option value={k}>{k}</option>{/each}
                    </select>
                  </label>
                  <label class="field"><span>Gruppe</span>
                    <input class="input" list="classify-groups" maxlength="60" disabled={!useGroup || phase === "applying"} bind:value={r.group} />
                  </label>
                </div>
                {#if useCategory && !r.movable && r.category !== r.was.category}
                  <Note>Dieses Bild liegt nicht direkt in einem Kartenordner und lässt sich hier nicht verschieben.</Note>
                {/if}
                <label class="check take">
                  <input type="checkbox" bind:checked={r.take} disabled={!c || phase === "applying"} />
                  <span>Übernehmen<small>{c ? describe(c) : "Keine Änderung"}</small></span>
                </label>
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

    <form class="foot" onsubmit={apply}>
      <div class="switches">
        <label class="check"><input type="checkbox" bind:checked={useGroup} disabled={phase === "applying"} />Gruppe übernehmen</label>
        <label class="check"><input type="checkbox" bind:checked={useCategory} disabled={phase === "applying"} />In Kategorie-Ordner verschieben</label>
      </div>
      <button type="button" class="btn quiet" disabled={!changed.length || phase === "applying"}
        onclick={() => { const on = chosen.length < changed.length; changed.forEach((r) => (r.take = on)); }}>
        {changed.length && chosen.length === changed.length ? "Keine anhaken" : `Alle mit Änderung anhaken (${changed.length})`}
      </button>
      <button class="btn primary" disabled={!chosen.length || phase !== "review"}>
        {phase === "applying" ? "Wird übernommen …" : `Übernehmen (${chosen.length})`}
      </button>
    </form>
  {/if}
</Dialog>

<style>
  .head { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; margin-bottom: 18px; }
  .progress { display: flex; align-items: center; gap: 14px; min-height: 42px; font-variant-numeric: tabular-nums; }
  progress { flex: 1; min-width: 60px; height: 8px; accent-color: var(--accent); }
  ul { margin: 0; padding: 0; list-style: none; }
  li { display: grid; grid-template-columns: 168px minmax(0, 1fr); gap: 18px; padding: 18px 0; border-top: 1px solid var(--line); }
  .thumb { height: 168px; background: var(--mat); border-radius: var(--r-img); overflow: hidden; }
  .thumb img { width: 100%; height: 100%; object-fit: contain; }
  li.taken .thumb { box-shadow: 0 0 0 3px var(--select); }
  .info { gap: 10px; overflow-wrap: anywhere; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .chip { min-height: 32px; padding: 4px 10px; border: 1px solid var(--line); border-radius: var(--r); background: var(--raised); text-align: left; cursor: pointer; font-size: 13px; }
  .chip:hover:not(:disabled) { background: var(--hover); }
  .chip b { font-weight: 580; }
  .edit { display: grid; grid-template-columns: 150px minmax(0, 260px); gap: 12px; }
  select:disabled, .input:disabled { opacity: 0.55; cursor: not-allowed; }
  .take { align-self: flex-start; }
  .foot { position: sticky; bottom: -1px; z-index: 2; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 0 -24px -22px; padding: 12px 24px; border-top: 1px solid var(--line); background: var(--surface); }
  .switches { display: flex; flex-wrap: wrap; gap: 0 20px; margin-right: auto; }
  @media (max-width: 760px) {
    li { grid-template-columns: 92px minmax(0, 1fr); gap: 12px; }
    .thumb { height: 92px; }
    .edit { grid-template-columns: minmax(0, 1fr); }
    .chip { min-height: 40px; }
    .foot { margin: 0 -16px -18px; padding: 8px 16px 12px; }
    .foot .btn { flex: 1 1 auto; white-space: normal; }
  }
</style>
