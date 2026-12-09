<script>
  import { onMount } from "svelte";
  import { route } from "@lib/router.svelte.js";
  import "./modules/index.js";
  import { findPage, loadModules } from "@lib/modules.svelte.js";
  import { checkVersion, version } from "@lib/version.svelte.js";
  import { ask, mayLeave, ui } from "@lib/ui.svelte.js";
  import { store, boot, refreshStatus } from "@lib/store.svelte.js";
  import { api, post } from "@lib/api.js";
  import Sidebar from "./shell/Sidebar.svelte";
  import CommandPalette from "./shell/CommandPalette.svelte";
  import Toasts from "./ui/Toasts.svelte";
  import Confirm from "./ui/Confirm.svelte";
  import Login from "./ui/Login.svelte";
  import Button from "./ui/Button.svelte";
  import Card from "./ui/Card.svelte";
  import Skeleton from "./ui/Skeleton.svelte";
  import Placeholder from "./pages/Placeholder.svelte";
  import OverlayFallback from "./ui/OverlayFallback.svelte";
  import ShortcutHelp from "./ui/ShortcutHelp.svelte";
  import ResultView from "./result/ResultView.svelte";
  import CardView from "./kartei/CardView.svelte";
  import RefView from "./kartei/RefView.svelte";
  import CompareView from "./result/CompareView.svelte";
  import "@lib/facefix.svelte.js"; // meldet fertige Korrekturen auf jeder Seite (wie in der bisherigen Oberflaeche)

  const page = $derived(findPage(route.page));
  const View = $derived(page?.component);

  let modulesError = $state("");
  let needLogin = $state(false);
  let palette = $state(false);

  async function checkAuth() {
    try {
      const a = await api("/api/auth/state");
      needLogin = a.required && !a.logged_in;
    } catch {}
    return !needLogin;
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
  function keydown(e) {
    // Strg/Cmd+K oeffnet die Befehlspalette; "/" nur ausserhalb von Eingaben.
    const typing = e.target.closest?.("input, textarea, select, [contenteditable]");
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); palette = !palette; }
    else if (e.key === "/" && !typing && !palette && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); palette = true; }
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
    if (await ask({ title: "Neue Version laden?", text: "Die Seite lädt neu. Nicht abgeschickte Eingaben gehen verloren. Laufende und wartende Aufträge sind nicht betroffen.", confirm: "Neu laden" })) location.reload();
  }
  $effect(() => {
    document.title = `${page ? page.title + " – " : ""}no0bz Production Studio`;
    scrollTo(0, 0);
  });
</script>

<svelte:window onkeydown={keydown} />

{#if needLogin}
  <Login onok={() => { needLogin = false; start(); }} />
{:else}
  <Sidebar {page} onsearch={() => (palette = true)} />

  <div class="px-4 pt-[4.5rem] pb-28 md:pt-6 md:pr-6 md:pb-10 md:pl-[5.5rem] lg:pl-[16.5rem]">
    {#if version.outdated}
      <Card class="mx-auto mb-4 flex max-w-6xl flex-wrap items-center justify-between gap-3 border-accent/40 px-4 py-3">
        <span>Es gibt eine neue Version der Oberfläche.</span>
        <Button size="sm" variant="primary" onclick={reload}>Neu laden</Button>
      </Card>
    {/if}
    <main id="main">
      {#if store.ready}
        {#key page?.id}
          <div class="animate-[rise_240ms_var(--ease-out-soft)]">
            {#if View}<View />{:else if page}<Placeholder title={page.title} id={page.id} />{:else}<Placeholder title="Keine Seite verfügbar" id="" />{/if}
          </div>
        {/key}
      {:else if store.bootError || modulesError}
        <Card class="mx-auto mt-16 flex max-w-lg flex-col gap-4 p-8">
          <h1 class="text-xl font-semibold">Das Studio konnte nicht laden</h1>
          <p class="text-bad">{store.bootError || modulesError}</p>
          <div><Button onclick={start}>Erneut versuchen</Button></div>
        </Card>
      {:else}
        <div class="mx-auto flex max-w-6xl flex-col gap-6 pt-2" aria-busy="true"><Skeleton class="h-16 w-80" /><div class="grid gap-4 lg:grid-cols-3"><Skeleton class="h-44 lg:col-span-2" /><Skeleton class="h-44" /></div><Skeleton class="h-48" /></div>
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
  {:else if route.params.vergleich}
    {#key location.hash}<OverlayFallback hash={location.hash} />{/key}
  {/if}
{/if}
{#if ui.help}<ShortcutHelp />{/if}
{#if palette}<CommandPalette onclose={() => (palette = false)} />{/if}
<Toasts />
{#if ui.ask}{#key ui.ask}<Confirm ask={ui.ask} />{/key}{/if}
