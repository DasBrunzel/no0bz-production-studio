<script>
  // Vorschlaege zur Szene. Der Text aendert sich erst mit „Übernehmen“.
  import { accept, discard, helper as h, improve, stopWaiting, translate, undo } from "../lib/assist.svelte.js";
  import { form } from "../lib/store.svelte.js";
  import { toast } from "../lib/ui.svelte.js";
  import Icon from "./Icon.svelte";
  import ModelSetup from "./ModelSetup.svelte";
  import Note from "./Note.svelte";

  const MAX = 4000;
  const r = $derived(h.result);
  const tooLong = $derived(form.scene.length > MAX);
  const ready = $derived(form.scene.trim() && !tooLong && !h.busy);
  const source = $derived(
    !r ? "" : r.provider === "ollama" || r.provider === "llm" ? "Mit deinem lokalen Sprachmodell (Ollama)" : r.kind === "translate" ? "Mit dem lokalen Übersetzer (Opus-MT)" : "Nach festen Regeln, ohne Sprachmodell"
  );
  const needsTranslator = $derived(!!r?.notes.some((n) => /Uebersetz|Übersetz/.test(n)));
</script>

<div class="row">
  <button type="button" class="btn" disabled={!ready} onclick={translate}><Icon name="language" size={16} />Übersetzen (DE→EN)</button>
  <button type="button" class="btn" disabled={!ready} onclick={improve}><Icon name="pen" size={16} />Prompt verbessern</button>
  {#if h.undo}<button type="button" class="btn quiet" onclick={undo}><Icon name="undo" size={16} />Früherer Text</button>{/if}
</div>
{#if tooLong}<Note tone="warn">Für Übersetzen und Verbessern darf die Szene höchstens {MAX} Zeichen lang sein.</Note>{/if}

<div class="live" aria-live="polite">
  {#if h.busy}
    <div class="row">
      <progress aria-label="Wird bearbeitet"></progress>
      <span>{h.busy === "translate" ? "Wird übersetzt …" : "Vorschlag wird erstellt …"} <span class="muted">Mit Ollama kann das bis zu zwei Minuten dauern.</span></span>
      <button type="button" class="btn quiet" onclick={stopWaiting}>Nicht warten</button>
    </div>
  {/if}
  {#if h.error}<Note tone="bad">{h.error}</Note>{/if}
</div>

{#if h.setup}
  <div class="panel">
    <ModelSetup kind="translate" onready={() => { h.setup = false; h.error = ""; toast("Der Übersetzer ist bereit."); }} />
  </div>
{/if}

{#if r}
  <div class="panel stack">
    <div>
      <h3><label for="scene-draft">{r.kind === "translate" ? "Übersetzung" : "Verbesserter Prompt"}</label></h3>
      <p class="muted small">{source}. Du kannst den Vorschlag vor dem Übernehmen ändern.</p>
    </div>
    <textarea id="scene-draft" rows="6" bind:value={h.draft}></textarea>
    {#if form.scene !== r.original}
      <Note tone="warn">Du hast die Szene inzwischen geändert. „Übernehmen“ ersetzt auch diese Änderungen.</Note>
    {/if}
    {#if r.changes.length}
      <div><h4>Geändert</h4><ul>{#each r.changes as c}<li>{c}</li>{/each}</ul></div>
    {:else if r.kind === "assist" && r.improved === r.original.trim()}
      <p class="muted">Der Assistent schlägt keine Änderung am Text vor.</p>
    {/if}
    {#if r.notes.length}
      <div>
        <h4>Hinweise</h4>
        <ul>{#each r.notes as n}<li>{n}</li>{/each}</ul>
        {#if needsTranslator}<p class="small"><a href="#/einstellungen">Übersetzer unter Einstellungen prüfen</a></p>{/if}
      </div>
    {/if}
    <details>
      <summary>Zum Vergleich</summary>
      <div class="stack">
        <div><h4>Ursprünglicher Text</h4><div class="prose">{r.original}</div></div>
        {#if r.translated && r.translated !== r.improved}<div><h4>Reine Übersetzung</h4><div class="prose">{r.translated}</div></div>{/if}
      </div>
    </details>
    <div class="row">
      <button type="button" class="btn primary" disabled={!h.draft.trim()} onclick={accept}>Übernehmen</button>
      <button type="button" class="btn" onclick={discard}>Verwerfen</button>
    </div>
  </div>
{/if}

<style>
  .live:empty { display: none; }
  progress { width: 90px; height: 6px; accent-color: var(--accent); }
  .panel { padding: 16px 18px; border: 1px solid var(--line); border-radius: 10px; background: var(--surface); }
  h4 { margin: 0 0 4px; font-size: 13px; font-weight: 560; color: var(--muted); }
  ul { margin: 0; padding-left: 18px; max-width: 78ch; overflow-wrap: anywhere; }
  li + li { margin-top: 4px; }
</style>
