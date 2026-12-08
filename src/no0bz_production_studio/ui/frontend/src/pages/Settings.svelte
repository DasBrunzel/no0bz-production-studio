<script>
  import { onMount } from "svelte";
  import { route, swapOverlay } from "../lib/router.svelte.js";
  import { api, explain, put } from "../lib/api.js";
  import { num } from "../lib/labels.js";
  import { store, reloadLimits } from "../lib/store.svelte.js";
  import { fail, toast } from "../lib/ui.svelte.js";
  import Icon from "../components/Icon.svelte";
  import Cleanup from "../components/Cleanup.svelte";
  import ConfigSettings from "../components/ConfigSettings.svelte";
  import ModelCatalog from "../components/ModelCatalog.svelte";
  import HfToken from "../components/HfToken.svelte";
  import ModelCopy from "../components/ModelCopy.svelte";
  import ModelUrlDownload from "../components/ModelUrlDownload.svelte";
  import ModelsCheck from "../components/ModelsCheck.svelte";
  import LlmSettings from "../components/LlmSettings.svelte";
  import ModelSetup from "../components/ModelSetup.svelte";
  import ProductionSettings from "../components/ProductionSettings.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import ThemeSwitch from "../components/ThemeSwitch.svelte";

  const PARTS = [
    ["allgemein", "Allgemein"],
    ["schutz", "Schutz"],
    ["pfade", "Pfade und Ports"],
    ["produktion", "Produktion"],
    ["modelle", "Modelle"],
    ["helfer", "Sprache und Erkennung"],
    ["darstellung", "Darstellung"],
    ["aufraeumen", "Aufräumen & Papierkorb"],
  ];
  let page = $state();
  let stopFollowing = () => {};

  /**
   * Zum Abschnitt springen. Die Bereiche darueber laden nach und verschieben ihn:
   * kurz nachfuehren, bis der Benutzer selbst etwas tut.
   */
  function jump(part) {
    stopFollowing();
    const scroll = () => document.getElementById("abschnitt-" + part)?.scrollIntoView({ block: "start" });
    const events = ["wheel", "touchstart", "pointerdown", "keydown"];
    const began = Date.now();
    let height = 0;
    let changed = began;
    // Zeitgeber statt ResizeObserver: laeuft auch, wenn der Tab gerade nicht gezeichnet wird.
    const timer = setInterval(() => {
      const now = Date.now();
      if (page.offsetHeight !== height) {
        height = page.offsetHeight;
        changed = now;
        scroll();
      }
      if (now - changed > 5000 || now - began > 20000) stop();
    }, 150);
    const stop = () => {
      clearInterval(timer);
      events.forEach((e) => removeEventListener(e, stop));
    };
    events.forEach((e) => addEventListener(e, stop, { passive: true }));
    stopFollowing = stop;
    scroll();
  }
  $effect(() => {
    const part = route.params.abschnitt;
    if (page && PARTS.some(([id]) => id === part)) jump(part);
    return () => stopFollowing();
  });
  function open(e, part) {
    if (e.ctrlKey || e.metaKey || e.shiftKey || e.button) return; // neuer Tab
    e.preventDefault();
    // Gleiche Seite: ohne Nachfrage, ungespeicherte Eingaben bleiben stehen.
    if (route.params.abschnitt === part) jump(part);
    else swapOverlay({ abschnitt: part }, []);
  }

  let s = $state.raw(null);
  let error = $state("");
  let saving = $state(false);
  let vram = $state(null);
  let args = $state("");

  function take(data) {
    s = data;
    vram = data.vram_gb_override;
    args = data.comfy_extra_args || "";
  }
  async function load() {
    error = "";
    try {
      take(await api("/api/settings"));
    } catch (e) {
      error = explain(e);
    }
  }
  onMount(load);

  async function save(fields, message) {
    saving = true;
    const draft = { vram, args };
    try {
      await put("/api/settings", fields);
      take(await api("/api/settings"));
      // Noch nicht gespeicherte Eingaben im jeweils anderen Feld behalten
      if (!("vram_gb_override" in fields)) vram = draft.vram;
      if (!("comfy_extra_args" in fields)) args = draft.args;
      toast(message);
      await reloadLimits();
    } catch (e) {
      fail(e);
    }
    saving = false;
  }

  function toggleExpert(e) {
    const on = e.currentTarget.checked;
    e.currentTarget.checked = s.expert; // zeigt immer den gespeicherten Stand
    save({ expert: on }, on ? "Experten-Modus eingeschaltet." : "Experten-Modus ausgeschaltet.");
  }
</script>

<header class="toolbar">
  <h1>Einstellungen</h1>
  <nav aria-label="Abschnitte">
    {#each PARTS as [id, label] (id)}
      <a class:danger={id === "aufraeumen"} href="#/einstellungen?abschnitt={id}" aria-current={route.params.abschnitt === id ? "true" : undefined} onclick={(e) => open(e, id)}>
        {#if id === "aufraeumen"}<Icon name="trash" size={15} />{/if}{label}
      </a>
    {/each}
  </nav>
</header>

<div class="page" bind:this={page}>
  {#if error}
    <section class="stack">
      <Note tone="warn">{error}</Note>
      <div><button type="button" class="btn" onclick={load}><Icon name="reload" />Erneut laden</button></div>
    </section>
  {:else if !s}
    <p class="muted">Wird geladen …</p>
  {:else}
    <section id="abschnitt-allgemein">
      <div class="stack about">
        <h2>Experten-Modus</h2>
        <p class="muted">Hebt Sperren auf: mehr Bilder pro Auftrag, größere Auflösungen, alle Workflows. Statt Verboten gibt es Warnungen.</p>
      </div>
      <div class="stack">
        <label class="switch">
          <input type="checkbox" role="switch" checked={s.expert} disabled={saving} onchange={toggleExpert} />
          <span>{s.expert ? "Eingeschaltet" : "Ausgeschaltet"}</span>
        </label>
        <p class="muted small">Zurzeit höchstens {store.info.max_count} Bilder pro Auftrag. Freigeben und Ablehnen machst weiterhin nur du.</p>
      </div>
    </section>

    <section>
      <div class="stack about">
        <h2>Grafikkarte</h2>
        <p class="muted">Ist der erkannte VRAM falsch, trägst du ihn hier selbst ein.</p>
      </div>
      <div class="stack">
        {#if s.gpu?.detected}<Mark icon="check" tone="ok" label="Erkannt" />{:else}<Note tone="warn">Keine Grafikkarte erkannt. Trage den VRAM von Hand ein.</Note>{/if}
        <dl class="facts">
          {#if s.gpu?.name}<dt>Modell</dt><dd>{s.gpu.name}</dd>{/if}
          {#if s.gpu?.vram_gb != null}<dt>Erkannter VRAM</dt><dd>{num(s.gpu.vram_gb)} GB</dd>{/if}
          <dt>Eigener Wert</dt><dd>{s.vram_gb_override != null ? `${num(s.vram_gb_override)} GB` : "keiner"}</dd>
          {#if s.vram_tier}<dt>Verwendete Stufe</dt><dd>{s.vram_tier} GB</dd>{/if}
        </dl>
        <form class="row end" onsubmit={(e) => { e.preventDefault(); save({ vram_gb_override: vram }, "VRAM-Wert gespeichert."); }}>
          <label class="field short"><span>VRAM (GB)</span><input class="input" type="number" min="1" max="512" step="any" required bind:value={vram} /></label>
          <button class="btn" disabled={saving || vram == null || vram === s.vram_gb_override}>Speichern</button>
          {#if s.vram_gb_override != null}
            <button type="button" class="btn quiet" disabled={saving} onclick={() => save({ vram_gb_override: null }, "VRAM wird wieder automatisch bestimmt.")}>Automatisch</button>
          {/if}
        </form>
      </div>
    </section>

    <section>
      <div class="stack about">
        <h2>ComfyUI starten</h2>
        <p class="muted">Diese Parameter sind beim Start unter <a href="#/system">System</a> vorausgefüllt.</p>
      </div>
      <form class="stack" onsubmit={(e) => { e.preventDefault(); save({ comfy_extra_args: args.trim() }, "Startparameter gespeichert."); }}>
        <label class="field"><span>Zusätzliche Startparameter</span>
          <input class="input mono" placeholder="--lowvram" spellcheck="false" autocapitalize="off" bind:value={args} />
        </label>
        <div><button class="btn" disabled={saving || args.trim() === (s.comfy_extra_args || "")}>Speichern</button></div>
      </form>
    </section>
  {/if}

  {#if store.info.content}
    <section id="abschnitt-schutz">
      <div class="stack about">
        <h2>Inhalte (Erwachsene)</h2>
        <p class="muted">Es gibt hier keinen Schalter: Die Regeln sind fest und stehen in docs/CONTENT_POLICY.md.</p>
      </div>
      <div class="stack">
        <Mark icon="shield" tone="ok" label="Regeln aktiv" />
        <ul class="muted small rules">
          <li><strong>Erwachsenen-Inhalt</strong> (Haken „NSFW“ oder Stichwörter im Text) gibt es nur mit erfundenen Figuren: Karte mit Alter ab 18 und Herkunft „Erfundene Figur“.</li>
          <li><strong>Fotos realer Personen:</strong> nie Erwachsenen-Inhalt, auch keine Badebekleidung, Unterwäsche oder Entkleiden.</li>
          <li><strong>Kinder und Jugendliche</strong> (Alter unter 18 in der Karte oder entsprechende Hinweise im Text): nie sexuelle Begriffe, Badebekleidung, Unterwäsche oder Entkleiden. Kinder-/Jugend-Karten brauchen die ausdrücklich gesetzte Herkunft „Erfundene Figur“ und einen dafür freigegebenen Workflow (derzeit gibt es keinen).</li>
          <li>Die Herkunft einer Karte ist deine Angabe; ohne Angabe gilt sie als Foto einer realen Person.</li>
        </ul>
        <p class="muted small">Grenzen: Stichwortlisten erkennen nicht jede Umschreibung, und ob eine Figur im Bild kindlich wirkt, wird nicht erkannt. Was ein Bildmodell bei einem erlaubten Auftrag zeichnet, steuert das Studio nicht.</p>
      </div>
    </section>
  {/if}

  <section id="abschnitt-pfade">
    <div class="stack about">
      <h2>Pfade und Ports</h2>
      <p class="muted">Steht in config/local.toml. Änderungen gelten erst nach einem Neustart des Studios.</p>
      <p class="muted small">Beim Speichern gehen eigene Kommentare in der Datei verloren. Die letzten zehn Fassungen bleiben daneben als local.toml.bak-Datum erhalten.</p>
    </div>
    <ConfigSettings />
  </section>

  <section id="abschnitt-produktion">
    <div class="stack about">
      <h2>Produktionsprojekte</h2>
      <p class="muted">Verbindet einen Projektordner, in den freigegebene Bilder kopiert werden können (Galerie, „Bereitstellen“). Das Studio kopiert nur, löscht nichts und überschreibt nichts.</p>
    </div>
    <ProductionSettings />
  </section>

  <section id="abschnitt-modelle">
    <div class="stack about">
      <h2>Modelle</h2>
      <p class="muted">„Modelle prüfen“ zeigt, welche Dateien ComfyUI für die Workflows findet. ComfyUI muss dafür laufen. Der Katalog darunter sucht direkt in den Ordnern und geht auch ohne.</p>
    </div>
    <ModelsCheck />
    <HfToken />
    <div class="full"><ModelCatalog /></div>
    <div class="full"><ModelUrlDownload /></div>
    <div class="full"><ModelCopy /></div>
  </section>

  <section id="abschnitt-helfer">
    <div class="stack about">
      <h2>Übersetzer</h2>
      <p class="muted">Übersetzt Szenenbeschreibungen vom Deutschen ins Englische, direkt auf deinem Rechner.</p>
    </div>
    <ModelSetup kind="translate" intro={false} />
  </section>

  <section>
    <div class="stack about">
      <h2>Sprachmodell (optional, lokal)</h2>
      <p class="muted">Formuliert Prompts mit Ollama um und übernimmt dann auch das Übersetzen. Ohne Sprachmodell arbeitet der Assistent nach festen Regeln.</p>
    </div>
    <div class="stack"><LlmSettings /></div>
  </section>

  <section>
    <div class="stack about">
      <h2>Bilderkennung</h2>
      <p class="muted">Schlägt unter <a href="#/referenzen">Referenzen</a> Kategorie und Gruppe vor, direkt auf deinem Rechner.</p>
    </div>
    <ModelSetup kind="classify" intro={false} />
  </section>

  <section>
    <div class="stack about">
      <h2>Gesichtsvergleich</h2>
      <p class="muted">Vergleicht Gesichter in Ergebnissen mit deinen Referenzen, direkt auf deinem Rechner.</p>
    </div>
    <ModelSetup kind="faces" intro={false} />
  </section>

  <section id="abschnitt-darstellung">
    <div class="stack about">
      <h2>Darstellung</h2>
      <p class="muted">Gilt nur in diesem Browser.</p>
    </div>
    <div><ThemeSwitch /></div>
  </section>

  <div id="abschnitt-aufraeumen" class="cleanup"><Cleanup /></div>
</div>

<style>
  .full { grid-column: 1 / -1; padding-top: 18px; }
  nav { order: 1; flex-basis: 100%; display: flex; flex-wrap: wrap; gap: 6px; }
  nav a { display: inline-flex; align-items: center; gap: 6px; min-height: 32px; padding: 4px 12px; border: 1px solid var(--line); border-radius: 16px; text-decoration: none; font-size: 13px; }
  nav a:hover { background: var(--hover); }
  nav a[aria-current] { border-color: var(--select); background: var(--hover); font-weight: 600; }
  nav a.danger { border-color: var(--bad); color: var(--bad); }
  [id^="abschnitt-"] { scroll-margin-top: 124px; }
  .cleanup { padding-top: 40px; }
  .page { max-width: 980px; }
  section { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: 16px 48px; padding: 26px 0; border-top: 1px solid var(--line); }
  section:first-child { border-top: 0; padding-top: 10px; }
  .about { gap: 5px; max-width: 42ch; }
  .short { width: 130px; }
  .switch { display: inline-flex; align-items: center; gap: 12px; width: fit-content; min-height: 36px; cursor: pointer; font-weight: 560; }
  .switch input { appearance: none; position: relative; width: 44px; height: 24px; border: 1px solid var(--field); border-radius: 12px; background: var(--bg); transition: background var(--ease); }
  .switch input::after { content: ""; position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: var(--muted); transition: transform var(--ease), background var(--ease); }
  .switch input:checked { background: var(--accent); border-color: var(--accent); }
  .switch input:checked::after { transform: translateX(20px); background: var(--on-accent); }
  @media (max-width: 760px) { section { grid-template-columns: minmax(0, 1fr); } }
  @media (max-width: 760px) {
    nav a { min-height: 40px; border-radius: 20px; }
    [id^="abschnitt-"] { scroll-margin-top: 60px; }
  }
</style>
