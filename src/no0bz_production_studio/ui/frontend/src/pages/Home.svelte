<script>
  // Startseite: laufender Auftrag, letzte Bilder und Karteien, Statistiken, Systemauslastung (Auslastung zunaechst nur Linux).
  import { onMount } from "svelte";
  import { api, cardImage, resultImage } from "../lib/api.js";
  import { duration } from "../lib/labels.js";
  import { openOverlay } from "../lib/router.svelte.js";
  import { store } from "../lib/store.svelte.js";
  import Note from "../components/Note.svelte";

  let home = $state.raw(null);
  let load = $state.raw(null);
  let error = $state("");

  const gb = (b) => (b / 2 ** 30).toFixed(1) + " GB";
  const mbs = (b) => (b / 2 ** 20).toFixed(1) + " MB/s";
  const pct = (a, b) => (b ? Math.round((100 * a) / b) : 0);
  const num = (v, unit = "") => (v == null ? "–" : v + unit);

  async function refreshHome() {
    try {
      home = await api("/api/home");
      error = "";
    } catch (e) {
      error = e.message;
    }
  }
  async function refreshLoad() {
    try {
      load = await api("/api/system/load");
    } catch {}
  }
  onMount(() => {
    refreshHome();
    refreshLoad();
    const a = setInterval(refreshHome, 6000);
    const b = setInterval(refreshLoad, 3000);
    return () => {
      clearInterval(a);
      clearInterval(b);
    };
  });
  const job = $derived(store.job);
  const st = $derived(home?.stats);
  const wf = (x) => (x ? x.workflow : "–");
</script>

<header class="toolbar"><h1>Start</h1></header>

<div class="page">
  {#if error}<Note tone="bad">{error}</Note>{/if}

  <section class="stack">
    <h2>Aufträge</h2>
    {#if job.state === "running"}
      <p><b>{job.summary?.name}</b> läuft: {job.results.length} von {job.summary?.count} fertig, {duration(job.elapsed)}. <a href="#/erzeugen">Ansehen</a></p>
    {:else}
      <p class="muted">Es läuft kein Auftrag.</p>
    {/if}
    <p class="muted small">{store.queue.queued.length} wartend{store.queue.paused ? " (pausiert)" : ""}. <a href="#/warteschlange">Warteschlange</a></p>
  </section>

  <section class="stack">
    <h2>Zuletzt erstellte Bilder</h2>
    {#if home?.recent_results?.length}
      <div class="strip">
        {#each home.recent_results as r (r.path)}
          <button type="button" class="tile" aria-label={r.name} onclick={() => { store.sequence = home.recent_results.map((x) => x.path); openOverlay({ ergebnis: r.path }); }}>
            <img src={resultImage(r.path)} alt="" loading="lazy" />
          </button>
        {/each}
      </div>
    {:else}<p class="muted">Noch keine Bilder.</p>{/if}
  </section>

  <section class="stack">
    <h2>Zuletzt bearbeitete Karteien</h2>
    {#if home?.recent_cards?.length}
      <div class="strip">
        {#each home.recent_cards as c (c.key)}
          <button type="button" class="tile cardtile" aria-label={c.title} onclick={() => openOverlay({ karte: c.key })}>
            {#if c.main_image}<img src={cardImage(c.key, c.main_image)} alt="" loading="lazy" />{/if}
            <span>{c.title}</span>
          </button>
        {/each}
      </div>
    {:else}<p class="muted">Noch keine Karteien.</p>{/if}
  </section>

  <section class="stack">
    <h2>Statistik</h2>
    {#if st && st.jobs}
      <dl class="facts">
        <dt>Aufträge / Bilder</dt><dd>{st.jobs} / {st.images}</dd>
        <dt>Meistgenutztes Modell</dt><dd class="mono">{wf(st.most_used)}{st.most_used ? ` (${st.most_used.jobs}×)` : ""}</dd>
        <dt>Schnellstes Modell</dt><dd class="mono">{wf(st.fastest)}{st.fastest ? ` (${st.fastest.avg_s_per_image} s pro Bild)` : ""}</dd>
        <dt>Durchschnittliche Renderzeit</dt><dd>{num(st.avg_s_per_image, " s pro Bild")}</dd>
        <dt>Meistgenutzte Kartei</dt><dd>{st.top_card ? `${st.top_card.title} (${st.top_card.count}×)` : "–"}</dd>
      </dl>
      <p class="muted small">Gezählt werden Aufträge seit der Einführung des Protokolls auf diesem Rechner. Fehlgeschlagene Aufträge zählen nicht in die Zeiten.</p>
    {:else}<p class="muted">Noch keine Aufträge protokolliert.</p>{/if}
  </section>

  <section class="stack">
    <h2>Systemauslastung</h2>
    {#if !load}
      <p class="muted">Wird gelesen …</p>
    {:else if !load.supported}
      <Note>{load.note}</Note>
    {:else}
      <dl class="facts load">
        <dt>CPU</dt><dd>{num(load.cpu_pct, " %")}{load.cpu_temp_c != null ? `, ${load.cpu_temp_c} °C` : ""}</dd>
        <dt>Arbeitsspeicher</dt><dd>{load.mem ? `${gb(load.mem.used)} von ${gb(load.mem.total)} (${pct(load.mem.used, load.mem.total)} %)` : "–"}</dd>
        <dt>GPU</dt><dd>{load.gpu ? `${load.gpu.name}: ${load.gpu.util_pct} %, ${gb(load.gpu.mem_used)} von ${gb(load.gpu.mem_total)}, ${load.gpu.temp_c} °C` : "nicht gefunden (nvidia-smi)"}</dd>
        <dt>Festplatte (Daten)</dt><dd>{load.disk ? `${gb(load.disk.free)} frei von ${gb(load.disk.total)}` : "–"}</dd>
        <dt>Lesen / Schreiben</dt><dd>{load.disk_io ? `${mbs(load.disk_io.read_bps)} / ${mbs(load.disk_io.write_bps)}` : "–"}</dd>
      </dl>
    {/if}
  </section>
</div>

<style>
  .page { display: flex; flex-direction: column; gap: 32px; max-width: 1100px; }
  .strip { display: flex; gap: 10px; overflow-x: auto; padding-bottom: 4px; }
  .tile { flex: none; width: 150px; height: 150px; border: 1px solid var(--line); border-radius: var(--r); background: var(--mat); padding: 0; cursor: pointer; overflow: hidden; position: relative; }
  .tile img { width: 100%; height: 100%; object-fit: cover; }
  .cardtile span { position: absolute; inset: auto 0 0 0; padding: 4px 8px; background: rgb(13 14 15 / 0.75); color: #fff; font-size: 12px; text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .load dd, .facts dd { overflow-wrap: anywhere; }
</style>
