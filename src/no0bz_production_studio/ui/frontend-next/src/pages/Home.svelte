<script>
  // Startseite: laufender Auftrag, letzte Bilder und Karteien, Statistik, Systemauslastung (Auslastung zunaechst nur Linux).
  import { onMount } from "svelte";
  import { api, cardImage, resultImage } from "@lib/api.js";
  import { duration } from "@lib/labels.js";
  import { openOverlay } from "@lib/router.svelte.js";
  import { store } from "@lib/store.svelte.js";
  import Button from "../ui/Button.svelte";
  import Card from "../ui/Card.svelte";
  import Badge from "../ui/Badge.svelte";
  import Meter from "../ui/Meter.svelte";
  import Skeleton from "../ui/Skeleton.svelte";

  let home = $state.raw(null);
  let load = $state.raw(null);
  let error = $state("");

  const gb = (b) => (b / 2 ** 30).toFixed(1);
  const mbs = (b) => (b / 2 ** 20).toFixed(1);
  const pct = (a, b) => (b ? Math.min(1, a / b) : 0);
  const val = (v, unit = "") => (v == null ? "–" : v + unit);

  async function refreshHome() {
    try { home = await api("/api/home"); error = ""; } catch (e) { error = e.message; }
  }
  async function refreshLoad() {
    try { load = await api("/api/system/load"); } catch {}
  }
  onMount(() => {
    refreshHome();
    refreshLoad();
    const a = setInterval(refreshHome, 6000);
    const b = setInterval(refreshLoad, 3000);
    return () => { clearInterval(a); clearInterval(b); };
  });

  const job = $derived(store.job);
  const running = $derived(job.state === "running");
  const part = $derived(running && job.max_steps > 0 ? Math.min(1, (job.step || 0) / job.max_steps) : null);
  const st = $derived(home?.stats);
  const hour = new Date().getHours();
  const greet = hour < 5 ? "Gute Nacht" : hour < 11 ? "Guten Morgen" : hour < 18 ? "Guten Tag" : "Guten Abend";
  const tone = (p) => (p > 0.9 ? "bad" : p > 0.75 ? "warn" : "accent");
</script>

<div class="mx-auto flex max-w-6xl flex-col gap-8 pt-2">
  <header class="flex animate-[rise_300ms_var(--ease-out-soft)] flex-wrap items-end justify-between gap-4">
    <div>
      <p class="text-[13px] font-medium text-accent">{greet}</p>
      <h1 class="text-3xl font-semibold tracking-tight">Was entsteht heute?</h1>
    </div>
    <div class="flex gap-2">
      <Button href="#/galerie">Galerie</Button>
      <Button variant="primary" href="#/erzeugen">Neu erzeugen</Button>
    </div>
  </header>

  {#if error}<Card class="border-bad/50 p-4 text-bad">{error}</Card>{/if}

  <!-- Auftrag + Kennzahlen -->
  <section class="grid gap-4 lg:grid-cols-3" aria-label="Aufträge und Kennzahlen">
    <Card class="flex flex-col gap-3 p-5 lg:col-span-2">
      <div class="flex items-center justify-between">
        <h2 class="text-[15px] font-semibold">Aufträge</h2>
        {#if running}<Badge tone="accent">läuft</Badge>{:else}<Badge>bereit</Badge>{/if}
      </div>
      {#if running}
        <p><b class="font-semibold">{job.summary?.name}</b> · {job.results.length} von {job.summary?.count} fertig · {duration(job.elapsed)}</p>
        <Meter value={part} label="Auftragsfortschritt" />
        <div><Button size="sm" href="#/erzeugen">Ansehen</Button></div>
      {:else}
        <p class="text-muted">Es läuft kein Auftrag.</p>
      {/if}
      <p class="text-[13px] text-muted">{store.queue.queued.length} wartend{store.queue.paused ? " (pausiert)" : ""} · <a class="text-fg underline decoration-line-strong underline-offset-4 hover:decoration-accent" href="#/warteschlange">Warteschlange</a></p>
    </Card>

    <Card class="grid grid-cols-2 gap-px overflow-hidden bg-line p-0">
      {#each [["Aufträge", st?.jobs], ["Bilder", st?.images], ["Ø Renderzeit", st?.avg_s_per_image != null ? `${st.avg_s_per_image} s` : null], ["Schnellstes Modell", st?.fastest ? `${st.fastest.avg_s_per_image} s` : null]] as [label, v] (label)}
        <div class="bg-surface p-4">
          <p class="text-xs text-muted">{label}</p>
          {#if !home}<Skeleton class="mt-1.5 h-7 w-16" />{:else}<p class="mt-0.5 text-2xl font-semibold tracking-tight tabular-nums">{v ?? "–"}</p>{/if}
        </div>
      {/each}
    </Card>
  </section>

  <!-- Zuletzt erstellte Bilder -->
  <section class="flex flex-col gap-3" aria-label="Zuletzt erstellte Bilder">
    <div class="flex items-baseline justify-between"><h2 class="text-[15px] font-semibold">Zuletzt erstellte Bilder</h2><a class="text-[13px] text-muted hover:text-fg" href="#/galerie">Alle ansehen</a></div>
    {#if !home}
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">{#each Array(6) as _, n (n)}<Skeleton class="aspect-square" />{/each}</div>
    {:else if home.recent_results?.length}
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {#each home.recent_results as r (r.path)}
          <button type="button" aria-label={r.name} class="group relative aspect-square overflow-hidden rounded-2xl border border-line bg-mat p-0 transition-[transform,border-color] duration-200 ease-out-soft hover:-translate-y-0.5 hover:border-accent" onclick={() => { store.sequence = home.recent_results.map((x) => x.path); openOverlay({ ergebnis: r.path }); }}>
            <img src={resultImage(r.path)} alt="" loading="lazy" class="size-full object-cover transition-transform duration-500 ease-out-soft group-hover:scale-105" />
          </button>
        {/each}
      </div>
    {:else}<p class="text-muted">Noch keine Bilder.</p>{/if}
  </section>

  <!-- Karteien -->
  <section class="flex flex-col gap-3" aria-label="Zuletzt bearbeitete Karteien">
    <div class="flex items-baseline justify-between"><h2 class="text-[15px] font-semibold">Zuletzt bearbeitete Karteien</h2><a class="text-[13px] text-muted hover:text-fg" href="#/kartei">Alle ansehen</a></div>
    {#if !home}
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">{#each Array(6) as _, n (n)}<Skeleton class="aspect-[4/5]" />{/each}</div>
    {:else if home.recent_cards?.length}
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">
        {#each home.recent_cards as c (c.key)}
          <button type="button" aria-label={c.title} class="group relative aspect-[4/5] overflow-hidden rounded-2xl border border-line bg-mat p-0 text-left transition-[transform,border-color] duration-200 ease-out-soft hover:-translate-y-0.5 hover:border-accent" onclick={() => openOverlay({ karte: c.key })}>
            {#if c.main_image}<img src={cardImage(c.key, c.main_image)} alt="" loading="lazy" class="size-full object-cover object-[50%_20%] transition-transform duration-500 ease-out-soft group-hover:scale-105" />{/if}
            <span class="absolute inset-x-0 bottom-0 truncate bg-gradient-to-t from-black/80 to-transparent px-3 pt-8 pb-2.5 text-[13px] font-medium text-white">{c.title}</span>
          </button>
        {/each}
      </div>
    {:else}<p class="text-muted">Noch keine Karteien.</p>{/if}
  </section>

  <!-- Systemauslastung -->
  <section class="flex flex-col gap-3 pb-8" aria-label="Systemauslastung">
    <h2 class="text-[15px] font-semibold">Systemauslastung</h2>
    {#if !load}
      <Skeleton class="h-32" />
    {:else if !load.supported}
      <Card class="p-4 text-muted">{load.note}</Card>
    {:else}
      <Card class="grid gap-x-8 gap-y-5 p-5 sm:grid-cols-2 lg:grid-cols-4">
        {#each [
          ["CPU", load.cpu_pct != null ? load.cpu_pct / 100 : null, `${val(load.cpu_pct, " %")}${load.cpu_temp_c != null ? ` · ${load.cpu_temp_c} °C` : ""}`],
          ["Arbeitsspeicher", load.mem ? pct(load.mem.used, load.mem.total) : null, load.mem ? `${gb(load.mem.used)} / ${gb(load.mem.total)} GB` : "–"],
          ["GPU", load.gpu ? load.gpu.util_pct / 100 : null, load.gpu ? `${load.gpu.util_pct} % · ${load.gpu.temp_c} °C` : "nicht gefunden"],
          ["GPU-Speicher", load.gpu ? pct(load.gpu.mem_used, load.gpu.mem_total) : null, load.gpu ? `${gb(load.gpu.mem_used)} / ${gb(load.gpu.mem_total)} GB` : "–"],
        ] as [label, p, text] (label)}
          <div class="flex flex-col gap-2">
            <div class="flex items-baseline justify-between"><span class="text-[13px] text-muted">{label}</span><span class="text-[13px] tabular-nums">{text}</span></div>
            <Meter value={p ?? 0} tone={tone(p ?? 0)} {label} />
          </div>
        {/each}
        <p class="text-[13px] text-muted sm:col-span-2 lg:col-span-4">
          Festplatte {load.disk ? `${gb(load.disk.free)} GB frei von ${gb(load.disk.total)} GB` : "–"}
          {#if load.disk_io} · Lesen {mbs(load.disk_io.read_bps)} MB/s · Schreiben {mbs(load.disk_io.write_bps)} MB/s{/if}
        </p>
      </Card>
    {/if}
  </section>
</div>
