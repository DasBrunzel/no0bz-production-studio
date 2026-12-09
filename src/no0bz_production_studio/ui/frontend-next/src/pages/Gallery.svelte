<script>
  import { onMount } from "svelte";
  import { resultImage } from "@lib/api.js";
  import { STATUS, similarity, uniq } from "@lib/labels.js";
  import { openOverlay } from "@lib/router.svelte.js";
  import { store, chosen, galleryFilter as f, loadResults } from "@lib/store.svelte.js";
  import { isFix } from "@lib/facefix.svelte.js";
  import { trashResults } from "@lib/trash.js";
  import { fail, ui } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Badge from "../ui/Badge.svelte";
  import Button from "../ui/Button.svelte";
  import FilterSelect from "../ui/FilterSelect.svelte";
  import Mark from "../ui/Mark.svelte";
  import Skeleton from "../ui/Skeleton.svelte";
  import ExportDialog from "../gallery/ExportDialog.svelte";
  import ProductionDialog from "../gallery/ProductionDialog.svelte";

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
  const badge = {
    unreviewed: "bg-black/80 text-warn",
    approved: "bg-ok-fill text-white",
    rejected: "bg-bad-fill text-white",
  };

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

<div class="mx-auto flex max-w-[88rem] flex-col gap-6">
  <header class="flex flex-col gap-4">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-3xl font-semibold tracking-tight">Galerie</h1>
        <p class="text-muted tabular-nums">{list.length} von {store.results.length} Bildern</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <Button disabled={!approved.length} title="Alle freigegebenen Bilder dieser Ansicht" onclick={() => (exporting = approved)}><Icon name="upload" size={16} />Freigegebene exportieren ({approved.length})</Button>
        <Button disabled={!approved.length} title="Alle freigegebenen Bilder dieser Ansicht in ein Produktionsprojekt kopieren" onclick={() => (providing = approved)}><Icon name="upload" size={16} />Bereitstellen ({approved.length})</Button>
        <Button variant="ghost" onclick={load} disabled={loading}><Icon name="reload" size={16} />Neu laden</Button>
      </div>
    </div>
    <div class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:max-w-2xl">
      <FilterSelect label="Status" bind:value={f.status} options={Object.entries(STATUS).map(([k, s]) => [k, s.label])} />
      <FilterSelect label="Projekt" bind:value={f.project} options={uniq(store.results.map((r) => r.project))} />
      <FilterSelect label="Engine" bind:value={f.engine} options={uniq(store.results.map((r) => r.engine))} />
    </div>
  </header>

  {#if list.length}
    <div class="grid grid-cols-2 gap-x-3 gap-y-5 sm:grid-cols-[repeat(auto-fill,minmax(230px,1fr))]">
      {#each list.slice(0, limit) as r (r.path)}
        {@const s = STATUS[r.status]}
        <article class="group relative min-w-0">
          <button type="button" class="block w-full p-0 text-left" onclick={() => open(r)}>
            <span class="relative block aspect-square overflow-hidden rounded-2xl border bg-mat transition-[border-color,box-shadow,transform] duration-200 ease-out-soft group-hover:-translate-y-0.5 {chosen.has(r.path) ? 'border-accent shadow-[0_0_0_2px_var(--accent)]' : 'border-line group-hover:border-line-strong'}">
              <img loading="lazy" src={resultImage(r.path)} alt="" class="size-full object-contain transition-transform duration-500 ease-out-soft group-hover:scale-[1.03]" />
              <span class="absolute top-2 left-2 grid size-7 place-items-center rounded-full {badge[r.status]}" title={s.label}><Icon name={s.icon} size={15} /><span class="sr-only">{s.label}</span></span>
            </span>
            <span class="flex min-w-0 flex-col gap-0.5 px-0.5 pt-2 text-[13px]">
              <b class="truncate font-medium" title={r.name}>{r.name}</b>
              <span class="truncate text-muted">{r.engine || "Engine unbekannt"}{r.format ? ", " + r.format : ""}</span>
              {#if isFix(r.workflow)}<span class="mt-1"><Badge tone="accent">Gesicht korrigiert</Badge></span>{/if}
              {#if r.production?.length}
                <span class="mt-1 flex flex-wrap gap-1">
                  <Badge tone="accent"><span title="In ein Produktionsprojekt kopiert">in Produktion</span></Badge>
                  {#if r.status !== "approved"}<Badge tone="warn"><span title="Im Studio nicht mehr freigegeben; die Kopie im Projekt bleibt, bitte von Hand prüfen">nicht mehr freigegeben</span></Badge>{/if}
                </span>
              {/if}
              {#if r.qc_similarity != null}
                {@const q = similarity(r.qc_similarity)}
                <Mark {...q} label={"Gesicht " + q.label} />
              {/if}
            </span>
          </button>
          <label class="absolute top-0 right-0 cursor-pointer p-2.5" title="Für Vergleich oder Export auswählen">
            <input type="checkbox" class="block size-5 cursor-pointer accent-accent drop-shadow" aria-label="{r.name} auswählen" checked={chosen.has(r.path)} onchange={(e) => (e.currentTarget.checked ? chosen.add(r.path) : chosen.delete(r.path))} />
          </label>
        </article>
      {/each}
    </div>
    {#if list.length > limit}
      <div class="flex justify-center"><Button onclick={() => (limit += 120)}>Weitere anzeigen ({list.length - limit} übrig)</Button></div>
    {/if}
  {:else if loading || !store.resultsLoaded}
    {#if loading}
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-[repeat(auto-fill,minmax(230px,1fr))]">{#each Array(8) as _, n (n)}<Skeleton class="aspect-square" />{/each}</div>
    {:else}
      <p class="py-12 text-muted">Die Galerie konnte nicht geladen werden. „Neu laden“ versucht es erneut.</p>
    {/if}
  {:else if store.results.length}
    <p class="py-12 text-muted">Kein Bild passt zu diesen Filtern.</p>
  {:else}
    <div class="max-w-[56ch] py-12">
      <h2 class="mb-1.5 text-lg font-semibold">Noch keine Bilder</h2>
      <p class="text-muted">Neue Ergebnisse erscheinen hier als „ungeprüft“. <a class="text-fg underline" href="#/erzeugen">Erstes Bild erzeugen</a></p>
    </div>
  {/if}
</div>

{#if selected.length}
  <div class="sticky bottom-4 z-10 mx-auto mt-6 flex max-w-fit flex-wrap items-center justify-center gap-2 rounded-2xl border border-line-strong bg-raised/95 p-3 shadow-glow backdrop-blur max-md:bottom-[calc(4.5rem+env(safe-area-inset-bottom))] max-md:max-w-full">
    <b class="mr-2 font-semibold tabular-nums">{selected.length} ausgewählt{hidden ? `, davon ${hidden} ausgeblendet` : ""}</b>
    <Button size="sm" variant={selected.length === 2 ? "primary" : "secondary"} disabled={selected.length !== 2} onclick={compare}><Icon name="compare" size={16} />{selected.length === 2 ? "Vergleichen" : "Vergleichen (genau 2 wählen)"}</Button>
    <Button size="sm" onclick={() => (providing = selected)}><Icon name="upload" size={16} />Bereitstellen</Button>
    <Button size="sm" onclick={() => (exporting = selected)}><Icon name="upload" size={16} />Freigegebene exportieren</Button>
    <Button size="sm" variant="danger" disabled={trashing} onclick={trash}><Icon name="trash" size={16} />In den Papierkorb</Button>
    <Button size="sm" variant="ghost" onclick={() => chosen.clear()}>Auswahl aufheben</Button>
  </div>
{/if}

{#if exporting}<ExportDialog items={exporting} onclose={() => (exporting = null)} />{/if}
{#if providing}<ProductionDialog items={providing} onclose={() => (providing = null)} />{/if}
