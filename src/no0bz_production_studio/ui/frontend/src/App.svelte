<script>
  import { onMount } from "svelte";
  import { route } from "./lib/router.svelte.js";
  import "./modules/index.js";
  import { findPage, loadModules, moduleList } from "./lib/modules.svelte.js";
  import "./lib/facefix.svelte.js"; // meldet fertige Korrekturen auf jeder Seite
  import { duration } from "./lib/labels.js";
  import { checkVersion, version } from "./lib/version.svelte.js";
  import { ask, mayLeave, ui } from "./lib/ui.svelte.js";
  import { store, boot, refreshStatus } from "./lib/store.svelte.js";
  import Icon from "./components/Icon.svelte";
  import Toasts from "./components/Toasts.svelte";
  import AskDialog from "./components/AskDialog.svelte";
  import Note from "./components/Note.svelte";
  import Login from "./components/Login.svelte";
  import { api, post } from "./lib/api.js";
  import ResultView from "./overlays/ResultView.svelte";
  import CardView from "./overlays/CardView.svelte";
  import CompareView from "./overlays/CompareView.svelte";
  import ShortcutHelp from "./components/ShortcutHelp.svelte";
  import RefView from "./overlays/RefView.svelte";

  const page = $derived(findPage(route.page));
  const View = $derived(page?.component);
  const top = $derived(moduleList().flatMap((m) => m.pages).filter((p) => p.topOnMobile));
  const running = $derived(store.job.state === "running");
  const part = $derived(running && store.job.max_steps > 0 ? Math.min(1, (store.job.step || 0) / store.job.max_steps) : null);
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

  let modulesError = $state("");
  let needLogin = $state(false);
  let remote = $state(false); // Zugriff aus dem Netz: Abmelden anbieten
  async function checkAuth() {
    try {
      const a = await api("/api/auth/state");
      remote = a.required;
      needLogin = a.required && !a.logged_in;
    } catch {}
    return !needLogin;
  }
  async function logout() {
    await post("/api/auth/logout", {});
    needLogin = true;
    store.ready = false;
  }
  async function start() {
    modulesError = "";
    if (!(await checkAuth())) return;
    try {
      await loadModules();
      await boot();
    } catch (e) {
      modulesError = e.message;
    }
  }
  onMount(() => {
    const onAuth = () => { needLogin = true; store.ready = false; };
    window.addEventListener("studio-auth", onAuth);
    start();
    const timer = setInterval(() => store.ready && refreshStatus(), 15000);
    checkVersion();
    const versions = setInterval(checkVersion, 120000);
    document.addEventListener("visibilitychange", checkVersion);
    return () => {
      clearInterval(timer);
      clearInterval(versions);
      document.removeEventListener("visibilitychange", checkVersion);
      window.removeEventListener("studio-auth", onAuth);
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
    document.title = `${page ? page.title + " – " : ""}no0bz Production Studio`;
  });
  let links = $state();
  $effect(() => {
    page?.id;
    links?.querySelector("[aria-current]")?.scrollIntoView({ block: "nearest", inline: "nearest" });
    scrollTo(0, 0);
  });
</script>

{#if needLogin}
  <Login onok={() => { needLogin = false; start(); }} />
{:else}
<div class="app">
  <nav class="rail" aria-label="Hauptbereiche">
    <span class="brand"><b>no0bz</b><span> Production Studio</span></span>
    <div class="links" bind:this={links}>
      {#each moduleList() as m (m.id)}
        <div class="module" role="group" aria-label={m.title}>
          {#if !(m.pages.length === 1 && m.pages[0].title === m.title)}<span class="title" title={m.description}>{m.title}{#if m.status === "coming"}<em>bald</em>{/if}</span>{/if}
          {#each m.pages as p (p.id)}
            <a class:top={p.topOnMobile} href="#/{p.id}" aria-current={page?.id === p.id ? "page" : undefined}>
              <span class="ico"><Icon name={p.icon} size={21} />{#if p.badge}<p.badge />{/if}</span>
              {p.title}
            </a>
          {/each}
        </div>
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
      {#if remote}<button type="button" class="update" onclick={logout} title="Von diesem Gerät abmelden">Abmelden</button>{/if}
      <!-- Auf schmalen Bildschirmen oben statt in der unteren Leiste -->
      {#each top as p (p.id)}
        <a class="gear" href="#/{p.id}" aria-label={p.title} aria-current={page?.id === p.id ? "page" : undefined}><Icon name={p.icon} size={20} /></a>
      {/each}
    </div>
  </nav>

  <main>
    {#if store.ready}
      {#if View}
        <View />
      {:else}
        <div class="empty">
          <h2>{page ? page.title : "Keine Seite verfügbar"}</h2>
          <p>{page ? "Für diese Seite fehlt in dieser Version noch die Oberfläche." : "Es ist kein Modul mit Seiten aktiv."}</p>
        </div>
      {/if}
    {:else if store.bootError || modulesError}
      <div class="empty stack">
        <h2>Das Studio konnte nicht laden</h2>
        <Note tone="bad">{store.bootError || modulesError}</Note>
        <div><button type="button" class="btn" onclick={start}><Icon name="reload" />Erneut versuchen</button></div>
      </div>
    {:else}
      <p class="empty">Wird geladen …</p>
    {/if}
  </main>
</div>

{/if}

{#if store.ready && !needLogin}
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
  .rail { position: fixed; z-index: 10; inset: 0 auto 0 0; width: var(--rail); display: flex; flex-direction: column; background: var(--surface); border-right: 1px solid var(--line); overflow: hidden; }
  .brand { padding: 20px 0 18px; text-align: center; font-size: 13px; line-height: 1.25; letter-spacing: -0.01em; }
  .brand b { display: block; font-size: 16px; font-weight: 700; letter-spacing: -0.03em; }
  .brand span { color: var(--muted); }
  a { text-decoration: none; color: var(--muted); }
  /* Nur die Seiten scrollen, der Status unten bleibt sichtbar. Ohne Scrollleiste, sonst wird der Text abgeschnitten. */
  .links { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; gap: 6px; overflow: hidden auto; scrollbar-width: none; }
  .links::-webkit-scrollbar { display: none; }
  .module { display: flex; flex-direction: column; }
  .module + .module { padding-top: 8px; border-top: 1px solid var(--line); }
  .title { padding: 2px 8px 4px; color: var(--muted); font-size: 11.5px; line-height: 1.3; text-align: center; }
  .title em { display: block; font-style: normal; font-size: 11px; opacity: 0.85; }
  .links a { position: relative; display: flex; flex-direction: column; align-items: center; gap: 5px; padding: 9px 4px; font-size: 12px; transition: color var(--ease); }
  .links a:hover { color: var(--text); }
  .links a[aria-current] { color: var(--text); font-weight: 600; }
  .links a[aria-current] :global(svg) { color: var(--select); }
  .links a:focus-visible { outline-offset: -3px; }
  .ico { position: relative; display: flex; }
  .update { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 8px 4px; border: 1px solid var(--select); border-radius: var(--r); background: none; color: var(--text); font-size: 12px; line-height: 1.3; cursor: pointer; }
  .update:hover { background: var(--hover); }
  .status .gear { display: none; }
  .status { flex: none; margin-top: auto; border-top: 1px solid var(--line); padding: 14px 6px 16px; display: flex; flex-direction: column; gap: 14px; text-align: center; font-size: 12px; line-height: 1.35; }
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
    .links { position: fixed; inset: auto 0 0 0; flex-direction: row; gap: 0; overflow: auto hidden; background: var(--surface); border-top: 1px solid var(--line); padding-bottom: env(safe-area-inset-bottom); }
    .links a { flex: 1 0 auto; white-space: nowrap; padding: 9px 2px; gap: 3px; font-size: 11px; }
    .status { border-top: 0; margin: 0 0 0 auto; padding: 0; flex-direction: row; align-items: center; }
    .status a { flex-direction: row; min-height: 44px; white-space: nowrap; }
    .status:has(.job) .comfy { display: none; }
    .rail:has(.job) .brand span, .rail:has(.update) .brand span { display: none; }
    .update { flex-direction: row; min-height: 36px; padding: 4px 10px; white-space: nowrap; }
    .status:has(.update) .comfy { display: none; }
    .status:has(.job) .update span { display: none; }
    .module { display: contents; }
    .title, .links .top { display: none; }
    .status .gear { display: grid; place-items: center; width: 44px; margin-right: -12px; }
    .status .gear[aria-current] { color: var(--select); }
    .job { gap: 8px; }
    .meter { width: 24px; margin: 0; }
  }
</style>
