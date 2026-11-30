<script>
  import { onMount } from "svelte";
  import { route, PAGES } from "./lib/router.svelte.js";
  import "./lib/facefix.svelte.js"; // meldet fertige Korrekturen auf jeder Seite
  import { duration } from "./lib/labels.js";
  import { checkVersion, version } from "./lib/version.svelte.js";
  import { ask, mayLeave, ui } from "./lib/ui.svelte.js";
  import { store, boot, refreshStatus } from "./lib/store.svelte.js";
  import Icon from "./components/Icon.svelte";
  import Toasts from "./components/Toasts.svelte";
  import AskDialog from "./components/AskDialog.svelte";
  import Note from "./components/Note.svelte";
  import Generate from "./pages/Generate.svelte";
  import Queue from "./pages/Queue.svelte";
  import Gallery from "./pages/Gallery.svelte";
  import Kartei from "./pages/Kartei.svelte";
  import References from "./pages/References.svelte";
  import Settings from "./pages/Settings.svelte";
  import System from "./pages/System.svelte";
  import ResultView from "./overlays/ResultView.svelte";
  import CardView from "./overlays/CardView.svelte";
  import CompareView from "./overlays/CompareView.svelte";
  import ShortcutHelp from "./components/ShortcutHelp.svelte";
  import RefView from "./overlays/RefView.svelte";

  const VIEWS = { erzeugen: Generate, warteschlange: Queue, galerie: Gallery, kartei: Kartei, referenzen: References, einstellungen: Settings, system: System };
  const View = $derived(VIEWS[route.page]);
  const running = $derived(store.job.state === "running");
  const part = $derived(running && store.job.max_steps > 0 ? Math.min(1, (store.job.step || 0) / store.job.max_steps) : null);
  const waiting = $derived(store.queue.queued.length);
  const comfy = $derived(store.info?.comfy);
  const state = $derived(
    !store.online
      ? { tone: "bad", icon: "alert", text: "Studio offline" }
      : !comfy
        ? { tone: "", icon: "pending", text: "ComfyUI …" }
        : comfy.ok
          ? { tone: "ok", icon: "check", text: store.info.busy ? "ComfyUI aktiv" : "ComfyUI bereit" }
          : { tone: "bad", icon: "x", text: "ComfyUI aus" }
  );

  onMount(() => {
    boot();
    const timer = setInterval(() => store.ready && refreshStatus(), 15000);
    checkVersion();
    const versions = setInterval(checkVersion, 120000);
    document.addEventListener("visibilitychange", checkVersion);
    return () => {
      clearInterval(timer);
      clearInterval(versions);
      document.removeEventListener("visibilitychange", checkVersion);
    };
  });
  async function reload() {
    if (!(await mayLeave())) return;
    if (await ask({
      title: "Neue Version laden?",
      text: "Die Seite lädt neu. Nicht abgeschickte Eingaben unter „Erzeugen“ gehen verloren. Laufende und wartende Aufträge sind nicht betroffen.",
      confirm: "Neu laden",
    })) location.reload();
  }
  $effect(() => {
    document.title = `${PAGES.find((p) => p.id === route.page).label} – no0bz Production Studio`;
  });
  $effect(() => {
    route.page;
    scrollTo(0, 0);
  });
</script>

<div class="app">
  <nav class="rail" aria-label="Hauptbereiche">
    <span class="brand"><b>no0bz</b><span> Production Studio</span></span>
    <div class="links">
      {#each PAGES as p (p.id)}
        <a class={p.id} href="#/{p.id}" aria-current={route.page === p.id ? "page" : undefined}>
          <span class="ico">
            <Icon name={p.icon} size={21} />
            {#if p.id === "warteschlange" && (waiting || store.queue.paused)}
              <span class="badge" class:paused={store.queue.paused}>
                {#if store.queue.paused}<Icon name="pause" size={11} /><span class="sr">pausiert, </span>{/if}{#if waiting}{waiting}<span class="sr">&nbsp;Aufträge warten</span>{/if}
              </span>
            {/if}
          </span>
          {p.label}
        </a>
      {/each}
    </div>
    <div class="status">
      {#if version.outdated}<button type="button" class="update" title="Es gibt eine neue Version der Oberfläche" onclick={reload}><Icon name="reload" size={16} /><span>Neue Version laden</span></button>{/if}
      {#if running}
        <a class="job" href="#/erzeugen" title="Laufenden Auftrag ansehen">
          <span class="meter" class:open={part == null} aria-hidden="true"><i style:width={part == null ? undefined : `${part * 100}%`}></i></span>
          <span>{store.job.results.length}/{store.job.summary?.count ?? "?"} fertig</span>
          <span>{duration(store.job.elapsed)}</span>
        </a>
      {/if}
      <a class="comfy" href="#/system" title={comfy?.ok ? `ComfyUI ${comfy.version}, ${comfy.gpu}` : "Details unter System"}>
        <span class="t-{state.tone}"><Icon name={state.icon} size={15} /></span>{state.text}
      </a>
      <!-- Auf schmalen Bildschirmen oben statt in der unteren Leiste -->
      <a class="gear" href="#/einstellungen" aria-label="Einstellungen" aria-current={route.page === "einstellungen" ? "page" : undefined}><Icon name="gear" size={20} /></a>
    </div>
  </nav>

  <main>
    {#if store.ready}
      <View />
    {:else if store.bootError}
      <div class="empty stack">
        <h2>Das Studio konnte nicht laden</h2>
        <Note tone="bad">{store.bootError}</Note>
        <div><button type="button" class="btn" onclick={boot}><Icon name="reload" />Erneut versuchen</button></div>
      </div>
    {:else}
      <p class="empty">Wird geladen …</p>
    {/if}
  </main>
</div>

{#if store.ready}
  {#if route.params.ergebnis}
    <ResultView path={route.params.ergebnis} />
  {:else if route.params.vergleich && route.params.mit}
    <CompareView a={route.params.vergleich} b={route.params.mit} />
  {:else if route.params.karte}
    {#key route.params.karte}<CardView key={route.params.karte} image={route.params.bild} />{/key}
  {:else if route.params.ansicht}
    <RefView id={route.params.ansicht} />
  {/if}
{/if}
{#if ui.help}<ShortcutHelp />{/if}
<Toasts />
{#if ui.ask}
  {#key ui.ask}<AskDialog ask={ui.ask} />{/key}
{/if}

<style>
  .app { padding-left: var(--rail); }
  main { padding: 0 var(--pad) 48px; }
  .rail { position: fixed; z-index: 10; inset: 0 auto 0 0; width: var(--rail); display: flex; flex-direction: column; background: var(--surface); border-right: 1px solid var(--line); overflow-y: auto; }
  .brand { padding: 20px 0 18px; text-align: center; font-size: 13px; line-height: 1.25; letter-spacing: -0.01em; }
  .brand b { display: block; font-size: 16px; font-weight: 700; letter-spacing: -0.03em; }
  .brand span { color: var(--muted); }
  a { text-decoration: none; color: var(--muted); }
  .links { display: flex; flex-direction: column; }
  .links a { position: relative; display: flex; flex-direction: column; align-items: center; gap: 5px; padding: 12px 4px; font-size: 12px; transition: color var(--ease); }
  .links a:hover { color: var(--text); }
  .links a[aria-current] { color: var(--text); font-weight: 600; }
  .links a[aria-current] :global(svg) { color: var(--select); }
  .links a:focus-visible { outline-offset: -3px; }
  .ico { position: relative; display: flex; }
  .badge { position: absolute; left: 15px; top: -7px; display: flex; align-items: center; justify-content: center; gap: 1px; min-width: 18px; height: 18px; padding: 0 5px; border-radius: 9px; background: var(--accent); color: var(--on-accent); font-size: 11px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .badge.paused { padding: 0 4px; }
  .links a[aria-current] .badge :global(svg) { color: inherit; }
  .update { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 8px 4px; border: 1px solid var(--select); border-radius: var(--r); background: none; color: var(--text); font-size: 12px; line-height: 1.3; cursor: pointer; }
  .update:hover { background: var(--hover); }
  .status .gear { display: none; }
  .status { margin-top: auto; padding: 14px 6px 16px; display: flex; flex-direction: column; gap: 14px; text-align: center; font-size: 12px; line-height: 1.35; }
  .status a { display: flex; flex-direction: column; align-items: center; gap: 4px; }
  .status a:hover { color: var(--text); }
  .job { font-variant-numeric: tabular-nums; color: var(--text); }
  .meter { width: 56px; height: 3px; border-radius: 2px; background: var(--line); overflow: hidden; position: relative; margin-bottom: 3px; }
  .meter i { display: block; height: 100%; border-radius: inherit; background: var(--accent); transition: width 500ms linear; }
  .meter.open i { width: 40%; animation: run 1.6s ease-in-out infinite alternate; }
  @keyframes run { to { transform: translateX(150%); } }

  @media (max-width: 760px) {
    .app { padding: 48px 0 calc(64px + env(safe-area-inset-bottom)); }
    main { padding-bottom: 24px; }
    .rail { inset: 0 0 auto 0; width: auto; height: 48px; flex-direction: row; align-items: center; border-right: 0; border-bottom: 1px solid var(--line); overflow: visible; padding: 0 16px; }
    .brand { padding: 0; font-size: 15px; white-space: nowrap; }
    .brand b { display: inline; margin-right: 0.3em; font-size: 15px; }
    .links { position: fixed; inset: auto 0 0 0; flex-direction: row; background: var(--surface); border-top: 1px solid var(--line); padding-bottom: env(safe-area-inset-bottom); }
    .links a { flex: 1 1 auto; padding: 9px 2px; gap: 3px; font-size: 11px; }
    .status { margin: 0 0 0 auto; padding: 0; flex-direction: row; align-items: center; }
    .status a { flex-direction: row; min-height: 44px; white-space: nowrap; }
    .status:has(.job) .comfy { display: none; }
    .rail:has(.job) .brand span, .rail:has(.update) .brand span { display: none; }
    .update { flex-direction: row; min-height: 36px; padding: 4px 10px; white-space: nowrap; }
    .status:has(.update) .comfy { display: none; }
    .status:has(.job) .update span { display: none; }
    .links .einstellungen { display: none; }
    .status .gear { display: grid; place-items: center; width: 44px; margin-right: -12px; }
    .status .gear[aria-current] { color: var(--select); }
    .job { gap: 8px; }
    .meter { width: 24px; margin: 0; }
  }
</style>
