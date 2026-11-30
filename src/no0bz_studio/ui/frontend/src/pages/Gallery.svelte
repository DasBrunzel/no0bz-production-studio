<script>
  import { onMount } from "svelte";
  import { resultImage } from "../lib/api.js";
  import { STATUS, similarity, uniq } from "../lib/labels.js";
  import { openOverlay } from "../lib/router.svelte.js";
  import { store, galleryFilter as f, loadResults } from "../lib/store.svelte.js";
  import { fail } from "../lib/ui.svelte.js";
  import Filter from "../components/Filter.svelte";
  import Icon from "../components/Icon.svelte";
  import Mark from "../components/Mark.svelte";
  import More from "../components/More.svelte";

  let limit = $state(120);
  let loading = $state(false);
  const list = $derived(
    store.results.filter((r) => (!f.status || r.status === f.status) && (!f.project || r.project === f.project) && (!f.engine || r.engine === f.engine))
  );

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

  function open(r) {
    store.sequence = list.map((x) => x.path);
    openOverlay({ ergebnis: r.path });
  }
</script>

<header class="toolbar">
  <h1>Galerie</h1>
  <span class="count">{list.length} von {store.results.length}</span>
  <Filter label="Status" bind:value={f.status} options={Object.entries(STATUS).map(([k, s]) => [k, s.label])} />
  <Filter label="Projekt" bind:value={f.project} options={uniq(store.results.map((r) => r.project))} />
  <Filter label="Engine" bind:value={f.engine} options={uniq(store.results.map((r) => r.engine))} />
  <button type="button" class="btn" onclick={load} disabled={loading}><Icon name="reload" />Neu laden</button>
</header>

{#if list.length}
  <div class="grid results">
    {#each list.slice(0, limit) as r (r.path)}
      {@const s = STATUS[r.status]}
      <article class="tile">
        <button type="button" class="open" onclick={() => open(r)}>
          <span class="frame">
            <img loading="lazy" src={resultImage(r.path)} alt="" />
            <span class="badge {r.status}" title={s.label}><Icon name={s.icon} size={15} /><span class="sr">{s.label}</span></span>
          </span>
          <span class="caption">
            <b title={r.name}>{r.name}</b>
            <span class="line muted">{r.engine || "Engine unbekannt"}{r.format ? ", " + r.format : ""}</span>
            {#if r.qc_similarity != null}
              {@const q = similarity(r.qc_similarity)}
              <Mark {...q} label={"Gesicht " + q.label} />
            {/if}
          </span>
        </button>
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

<style>
  .badge { position: absolute; top: 8px; left: 8px; display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: rgb(13 14 15 / 0.82); color: #e6d36a; }
  .badge.approved { background: #2c7a4c; color: #fff; }
  .badge.rejected { background: #a93a33; color: #fff; }
</style>
