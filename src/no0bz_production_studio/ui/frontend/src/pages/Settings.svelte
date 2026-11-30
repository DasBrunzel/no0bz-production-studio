<script>
  import { onMount } from "svelte";
  import { api, explain, put } from "../lib/api.js";
  import { num } from "../lib/labels.js";
  import { store, reloadLimits } from "../lib/store.svelte.js";
  import { fail, toast } from "../lib/ui.svelte.js";
  import Icon from "../components/Icon.svelte";
  import Cleanup from "../components/Cleanup.svelte";
  import ConfigSettings from "../components/ConfigSettings.svelte";
  import ModelsCheck from "../components/ModelsCheck.svelte";
  import LlmSettings from "../components/LlmSettings.svelte";
  import ModelSetup from "../components/ModelSetup.svelte";
  import Mark from "../components/Mark.svelte";
  import Note from "../components/Note.svelte";
  import ThemeSwitch from "../components/ThemeSwitch.svelte";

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

<header class="toolbar"><h1>Einstellungen</h1></header>

<div class="page">
  {#if error}
    <section class="stack">
      <Note tone="warn">{error}</Note>
      <div><button type="button" class="btn" onclick={load}><Icon name="reload" />Erneut laden</button></div>
    </section>
  {:else if !s}
    <p class="muted">Wird geladen …</p>
  {:else}
    <section>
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

  <section>
    <div class="stack about">
      <h2>Pfade und Ports</h2>
      <p class="muted">Steht in config/local.toml. Änderungen gelten erst nach einem Neustart des Studios.</p>
      <p class="muted small">Beim Speichern gehen eigene Kommentare in der Datei verloren. Die letzten zehn Fassungen bleiben daneben als local.toml.bak-Datum erhalten.</p>
    </div>
    <ConfigSettings />
  </section>

  <section>
    <div class="stack about">
      <h2>Modelle</h2>
      <p class="muted">Vergleicht die Modelldateien der Workflows mit denen, die ComfyUI findet. ComfyUI muss dafür laufen.</p>
    </div>
    <ModelsCheck />
  </section>

  <section>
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

  <section>
    <div class="stack about">
      <h2>Darstellung</h2>
      <p class="muted">Gilt nur in diesem Browser.</p>
    </div>
    <div><ThemeSwitch /></div>
  </section>

  <Cleanup />
</div>

<style>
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
</style>
