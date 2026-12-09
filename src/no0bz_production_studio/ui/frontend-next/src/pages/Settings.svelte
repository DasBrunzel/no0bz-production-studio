<script>
  import { onMount } from "svelte";
  import { route, swapOverlay } from "@lib/router.svelte.js";
  import { api, explain, put } from "@lib/api.js";
  import { num } from "@lib/labels.js";
  import { store, reloadLimits } from "@lib/store.svelte.js";
  import { fail, toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Facts from "../ui/Facts.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Page from "../ui/Page.svelte";
  import Switch from "../ui/Switch.svelte";
  import ThemeToggle from "../shell/ThemeToggle.svelte";
  import Cleanup from "../system/Cleanup.svelte";
  import ConfigSettings from "../system/ConfigSettings.svelte";
  import HfToken from "../system/HfToken.svelte";
  import LlmSettings from "../system/LlmSettings.svelte";
  import ModelCatalog from "../system/ModelCatalog.svelte";
  import ModelCopy from "../system/ModelCopy.svelte";
  import ModelSetup from "../system/ModelSetup.svelte";
  import ModelUrlDownload from "../system/ModelUrlDownload.svelte";
  import ModelsCheck from "../system/ModelsCheck.svelte";
  import ProductionSettings from "../system/ProductionSettings.svelte";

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
  const row = "grid grid-cols-[minmax(0,5fr)_minmax(0,7fr)] gap-x-12 gap-y-4 border-t border-line py-7 first:border-t-0 first:pt-2 max-md:grid-cols-1 [&>[id]]:scroll-mt-28";
  const about = "flex max-w-[42ch] flex-col gap-1.5";
  const h2 = "text-lg font-semibold tracking-tight";
  const muted = "text-muted";
  const small = "text-[12.5px] text-muted";
  const stack = "flex min-w-0 flex-col gap-3";
</script>

<Page title="Einstellungen" max="max-w-5xl">
  <nav class="sticky top-0 z-10 -mx-1 flex flex-wrap gap-1.5 bg-bg/90 px-1 py-2 backdrop-blur" aria-label="Abschnitte">
    {#each PARTS as [id, label] (id)}
      <a
        class="inline-flex min-h-8 items-center gap-1.5 rounded-full border px-3 text-[13px] no-underline transition-colors hover:bg-hover max-md:min-h-10 {id === 'aufraeumen' ? 'border-bad-fill text-bad' : 'border-line'} {route.params.abschnitt === id ? 'border-accent bg-accent-soft font-semibold' : ''}"
        href="#/einstellungen?abschnitt={id}" aria-current={route.params.abschnitt === id ? "true" : undefined} onclick={(e) => open(e, id)}
      >{#if id === "aufraeumen"}<Icon name="trash" size={15} />{/if}{label}</a>
    {/each}
  </nav>

  <div bind:this={page}>
    {#if error}
      <section class={row}>
        <div class={stack}>
          <Note tone="warn">{error}</Note>
          <div><Button onclick={load}><Icon name="reload" size={16} />Erneut laden</Button></div>
        </div>
      </section>
    {:else if !s}
      <p class={muted}>Wird geladen …</p>
    {:else}
      <section id="abschnitt-allgemein" class={row}>
        <div class={about}>
          <h2 class={h2}>Experten-Modus</h2>
          <p class={muted}>Hebt Sperren auf: mehr Bilder pro Auftrag, größere Auflösungen, alle Workflows. Statt Verboten gibt es Warnungen.</p>
        </div>
        <div class={stack}>
          <Switch checked={s.expert} disabled={saving} onchange={toggleExpert} label={s.expert ? "Eingeschaltet" : "Ausgeschaltet"} />
          <p class={small}>Zurzeit höchstens {store.info.max_count} Bilder pro Auftrag. Freigeben und Ablehnen machst weiterhin nur du.</p>
        </div>
      </section>

      <section class={row}>
        <div class={about}>
          <h2 class={h2}>Grafikkarte</h2>
          <p class={muted}>Ist der erkannte VRAM falsch, trägst du ihn hier selbst ein.</p>
        </div>
        <div class={stack}>
          <div>{#if s.gpu?.detected}<Mark icon="check" tone="ok" label="Erkannt" />{:else}<Note tone="warn">Keine Grafikkarte erkannt. Trage den VRAM von Hand ein.</Note>{/if}</div>
          <Facts>
            {#if s.gpu?.name}<dt>Modell</dt><dd>{s.gpu.name}</dd>{/if}
            {#if s.gpu?.vram_gb != null}<dt>Erkannter VRAM</dt><dd>{num(s.gpu.vram_gb)} GB</dd>{/if}
            <dt>Eigener Wert</dt><dd>{s.vram_gb_override != null ? `${num(s.vram_gb_override)} GB` : "keiner"}</dd>
            {#if s.vram_tier}<dt>Verwendete Stufe</dt><dd>{s.vram_tier} GB</dd>{/if}
          </Facts>
          <form class="flex flex-wrap items-end gap-2" onsubmit={(e) => { e.preventDefault(); save({ vram_gb_override: vram }, "VRAM-Wert gespeichert."); }}>
            <Field label="VRAM (GB)" class="w-32"><Input type="number" min="1" max="512" step="any" required bind:value={vram} /></Field>
            <Button type="submit" disabled={saving || vram == null || vram === s.vram_gb_override}>Speichern</Button>
            {#if s.vram_gb_override != null}
              <Button variant="ghost" disabled={saving} onclick={() => save({ vram_gb_override: null }, "VRAM wird wieder automatisch bestimmt.")}>Automatisch</Button>
            {/if}
          </form>
        </div>
      </section>

      <section class={row}>
        <div class={about}>
          <h2 class={h2}>ComfyUI starten</h2>
          <p class={muted}>Diese Parameter sind beim Start unter <a class="text-fg underline" href="#/system">System</a> vorausgefüllt.</p>
        </div>
        <form class={stack} onsubmit={(e) => { e.preventDefault(); save({ comfy_extra_args: args.trim() }, "Startparameter gespeichert."); }}>
          <Field label="Zusätzliche Startparameter">
            <Input class="font-mono" placeholder="--lowvram" spellcheck="false" autocapitalize="off" bind:value={args} />
          </Field>
          <div><Button type="submit" disabled={saving || args.trim() === (s.comfy_extra_args || "")}>Speichern</Button></div>
        </form>
      </section>
    {/if}

    {#if store.info.content}
      <section id="abschnitt-schutz" class={row}>
        <div class={about}>
          <h2 class={h2}>Inhalte (Erwachsene)</h2>
          <p class={muted}>Es gibt hier keinen Schalter: Die Regeln sind fest und stehen in docs/CONTENT_POLICY.md.</p>
        </div>
        <div class={stack}>
          <div><Mark icon="shield" tone="ok" label="Regeln aktiv" /></div>
          <ul class="{small} m-0 flex list-disc flex-col gap-1.5 pl-5">
            <li><strong>Erwachsenen-Inhalt</strong> (Haken „NSFW“ oder Stichwörter im Text) gibt es nur mit erfundenen Figuren: Karte mit Alter ab 18 und Herkunft „Erfundene Figur“.</li>
            <li><strong>Fotos realer Personen:</strong> nie Erwachsenen-Inhalt, auch keine Badebekleidung, Unterwäsche oder Entkleiden.</li>
            <li><strong>Kinder und Jugendliche</strong> (Alter unter 18 in der Karte oder entsprechende Hinweise im Text): nie sexuelle Begriffe, Badebekleidung, Unterwäsche oder Entkleiden. Kinder-/Jugend-Karten brauchen die ausdrücklich gesetzte Herkunft „Erfundene Figur“ und einen dafür freigegebenen Workflow (derzeit gibt es keinen).</li>
            <li>Die Herkunft einer Karte ist deine Angabe; ohne Angabe gilt sie als Foto einer realen Person.</li>
          </ul>
          <p class={small}>Grenzen: Stichwortlisten erkennen nicht jede Umschreibung, und ob eine Figur im Bild kindlich wirkt, wird nicht erkannt. Was ein Bildmodell bei einem erlaubten Auftrag zeichnet, steuert das Studio nicht.</p>
        </div>
      </section>
    {/if}

    <section id="abschnitt-pfade" class={row}>
      <div class={about}>
        <h2 class={h2}>Pfade und Ports</h2>
        <p class={muted}>Steht in config/local.toml. Änderungen gelten erst nach einem Neustart des Studios.</p>
        <p class={small}>Beim Speichern gehen eigene Kommentare in der Datei verloren. Die letzten zehn Fassungen bleiben daneben als local.toml.bak-Datum erhalten.</p>
      </div>
      <ConfigSettings />
    </section>

    <section id="abschnitt-produktion" class={row}>
      <div class={about}>
        <h2 class={h2}>Produktionsprojekte</h2>
        <p class={muted}>Verbindet einen Projektordner, in den freigegebene Bilder kopiert werden können (Galerie, „Bereitstellen“). Das Studio kopiert nur, löscht nichts und überschreibt nichts.</p>
      </div>
      <ProductionSettings />
    </section>

    <section id="abschnitt-modelle" class={row}>
      <div class={about}>
        <h2 class={h2}>Modelle</h2>
        <p class={muted}>„Modelle prüfen“ zeigt, welche Dateien ComfyUI für die Workflows findet. ComfyUI muss dafür laufen. Der Katalog darunter sucht direkt in den Ordnern und geht auch ohne.</p>
      </div>
      <div class={stack}><ModelsCheck /><HfToken /></div>
      <div class="col-span-full pt-4"><ModelCatalog /></div>
      <div class="col-span-full pt-4"><ModelUrlDownload /></div>
      <div class="col-span-full pt-4"><ModelCopy /></div>
    </section>

    <section id="abschnitt-helfer" class={row}>
      <div class={about}>
        <h2 class={h2}>Übersetzer</h2>
        <p class={muted}>Übersetzt Szenenbeschreibungen vom Deutschen ins Englische, direkt auf deinem Rechner.</p>
      </div>
      <ModelSetup kind="translate" intro={false} />
    </section>

    <section class={row}>
      <div class={about}>
        <h2 class={h2}>Sprachmodell (optional, lokal)</h2>
        <p class={muted}>Formuliert Prompts mit Ollama um und übernimmt dann auch das Übersetzen. Ohne Sprachmodell arbeitet der Assistent nach festen Regeln.</p>
      </div>
      <LlmSettings />
    </section>

    <section class={row}>
      <div class={about}>
        <h2 class={h2}>Bilderkennung</h2>
        <p class={muted}>Schlägt unter <a class="text-fg underline" href="#/referenzen">Referenzen</a> Kategorie und Gruppe vor, direkt auf deinem Rechner.</p>
      </div>
      <ModelSetup kind="classify" intro={false} />
    </section>

    <section class={row}>
      <div class={about}>
        <h2 class={h2}>Gesichtsvergleich</h2>
        <p class={muted}>Vergleicht Gesichter in Ergebnissen mit deinen Referenzen, direkt auf deinem Rechner.</p>
      </div>
      <ModelSetup kind="faces" intro={false} />
    </section>

    <section id="abschnitt-darstellung" class={row}>
      <div class={about}>
        <h2 class={h2}>Darstellung</h2>
        <p class={muted}>Gilt nur in diesem Browser.</p>
      </div>
      <div class="max-w-xs"><ThemeToggle /></div>
    </section>

    <div id="abschnitt-aufraeumen" class="scroll-mt-28 pt-10"><Cleanup /></div>
  </div>
</Page>
