<script>
  import { onMount } from "svelte";
  import { resultImage } from "../lib/api.js";
  import { STATUS, similarity, uniq } from "../lib/labels.js";
  import { openOverlay } from "../lib/router.svelte.js";
  import { store, chosen, galleryFilter as f, loadResults } from "../lib/store.svelte.js";
  import { isFix } from "../lib/facefix.svelte.js";
  import ExportDialog from "../overlays/ExportDialog.svelte";
  import ProductionDialog from "../overlays/ProductionDialog.svelte";
  import { trashResults } from "../lib/trash.js";
  import { fail, ui } from "../lib/ui.svelte.js";
  import Filter from "../components/Filter.svelte";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import More from "../components/More.svelte";

  let limit = $state(120);
  let loading = $state(false);
  let trashing = $state(false);
  let providing = $state.raw(null); // Ergebnisse fuer die Bereitstellung im Produktionsprojekt, null = zu
  let exporting = $state.raw(null); // Ergebnisse fuer den Export, null = zu
  const list = $derived(
    store.results.filter((r) => (!f.status || r.status === f.status) && (!f.project || r.project === f.project) && (!f.engine || r.engine === f.engine))
  );

  const approved = $derived(list.filter((r) => r.status === "approved"));
  const selected = $derived(store.results.filter((r) => chosen.has(r.path)));
  const hidden = $derived.by(() => {
    const shown = new Set(list.map((r) => r.path));
    return selected.filter((r) => !shown.has(r.path)).length;
  });

  async function load() {
    loading = true;
    try {
      await loadResults();
    } catch (e) {
      fail(e);
    }
    loading = false;
  }
  onMount(load);

  function compare() {
    const [a, b] = [...chosen]; // in der Reihenfolge der Auswahl
    openOverlay({ vergleich: a, mit: b });
  }
  async function trash() {
    trashing = true;
    await trashResults(selected, hidden);
    trashing = false;
  }
  function keys(e) {
    if (e.key !== "?" || e.defaultPrevented || e.target.closest?.("input, textarea, select") || document.querySelector("dialog[open]")) return;
    e.preventDefault();
    ui.help = true;
  }
  function open(r) {
    store.sequence = list.map((x) => x.path);
    openOverlay({ ergebnis: r.path });
  }
</script>

<svelte:window onkeydown={keys} />

<header class="toolbar">
  <h1>Galerie</h1>
  <span class="count">{list.length} von {store.results.length}</span>
  <Filter label="Status" bind:value={f.status} options={Object.entries(STATUS).map(([k, s]) => [k, s.label])} />
  <Filter label="Projekt" bind:value={f.project} options={uniq(store.results.map((r) => r.project))} />
  <Filter label="Engine" bind:value={f.engine} options={uniq(store.results.map((r) => r.engine))} />
  <button type="button" class="btn" disabled={!approved.length} title="Alle freigegebenen Bilder dieser Ansicht" onclick={() => (exporting = approved)}><Icon name="upload" />Freigegebene exportieren ({approved.length})</button>
  <button type="button" class="btn" disabled={!approved.length} title="Alle freigegebenen Bilder dieser Ansicht in ein Produktionsprojekt kopieren" onclick={() => (providing = approved)}><Icon name="upload" />Bereitstellen ({approved.length})</button>
  <button type="button" class="btn" onclick={load} disabled={loading}><Icon name="reload" />Neu laden</button>
</header>

{#if list.length}
  <div class="grid results">
    {#each list.slice(0, limit) as r (r.path)}
      {@const s = STATUS[r.status]}
      <article class="tile" class:selected={chosen.has(r.path)}>
        <button type="button" class="open" onclick={() => open(r)}>
          <span class="frame">
            <img loading="lazy" src={resultImage(r.path)} alt="" />
            <span class="badge {r.status}" title={s.label}><Icon name={s.icon} size={15} /><span class="sr">{s.label}</span></span>
          </span>
          <span class="caption">
            <b title={r.name}>{r.name}</b>
            <span class="line muted">{r.engine || "Engine unbekannt"}{r.format ? ", " + r.format : ""}</span>
            {#if isFix(r.workflow)}<span class="tags"><span class="tag group">Gesicht korrigiert</span></span>{/if}
            {#if r.production?.length}<span class="tags"><span class="tag group" title="In ein Produktionsprojekt kopiert">in Produktion</span>{#if r.status !== "approved"}<span class="tag" title="Im Studio nicht mehr freigegeben; die Kopie im Projekt bleibt, bitte von Hand prüfen">nicht mehr freigegeben</span>{/if}</span>{/if}
            {#if r.qc_similarity != null}
              {@const q = similarity(r.qc_similarity)}
              <Mark {...q} label={"Gesicht " + q.label} />
            {/if}
          </span>
        </button>
        <label class="pick" title="Für Vergleich oder Export auswählen">
          <input type="checkbox" aria-label="{r.name} auswählen" checked={chosen.has(r.path)} onchange={(e) => (e.currentTarget.checked ? chosen.add(r.path) : chosen.delete(r.path))} />
        </label>
      </article>
    {/each}
  </div>
  <More total={list.length} bind:limit />
{:else if loading || !store.resultsLoaded}
  <p class="empty">{loading ? "Wird geladen …" : "Die Galerie konnte nicht geladen werden. „Neu laden“ versucht es erneut."}</p>
{:else if store.results.length}
  <p class="empty">Kein Bild passt zu diesen Filtern.</p>
{:else}
  <div class="empty">
    <h2>Noch keine Bilder</h2>
    <p>Neue Ergebnisse erscheinen hier als „ungeprüft“. <a href="#/erzeugen">Erstes Bild erzeugen</a></p>
  </div>
{/if}

{#if selected.length}
  <div class="bulk">
    <b>{selected.length} ausgewählt{hidden ? `, davon ${hidden} ausgeblendet` : ""}</b>
    <button type="button" class="btn" class:primary={selected.length === 2} disabled={selected.length !== 2} onclick={compare}><Icon name="compare" size={16} />{selected.length === 2 ? "Vergleichen" : "Vergleichen (genau 2 wählen)"}</button>
    <button type="button" class="btn" onclick={() => (providing = selected)}><Icon name="upload" size={16} />Bereitstellen</button>
    <button type="button" class="btn" onclick={() => (exporting = selected)}><Icon name="upload" size={16} />Freigegebene exportieren</button>
    <button type="button" class="btn danger" disabled={trashing} onclick={trash}><Icon name="trash" size={16} />In den Papierkorb</button>
    <button type="button" class="btn quiet" onclick={() => chosen.clear()}>Auswahl aufheben</button>
  </div>
{/if}

{#if exporting}<ExportDialog items={exporting} onclose={() => (exporting = null)} />{/if}
{#if providing}<ProductionDialog items={providing} onclose={() => (providing = null)} />{/if}

<style>
  .pick { position: absolute; top: 0; right: 0; padding: 10px 10px 14px 14px; cursor: pointer; }
  .pick input { display: block; width: 20px; height: 20px; }
  .badge { position: absolute; top: 8px; left: 8px; display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: rgb(13 14 15 / 0.82); color: #e6d36a; }
  .badge.approved { background: #2c7a4c; color: #fff; }
  .badge.rejected { background: #a93a33; color: #fff; }
</style>
