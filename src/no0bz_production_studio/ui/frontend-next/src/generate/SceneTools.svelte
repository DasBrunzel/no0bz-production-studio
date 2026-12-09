<script>
  // Vorschlaege zur Szene. Der Text aendert sich erst mit „Übernehmen“.
  import { accept, discard, helper as h, improve, stopWaiting, translate, undo } from "@lib/assist.svelte.js";
  import { form } from "@lib/store.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Card from "../ui/Card.svelte";
  import Meter from "../ui/Meter.svelte";
  import Note from "../ui/Note.svelte";
  import Textarea from "../ui/Textarea.svelte";

  const MAX = 4000;
  const r = $derived(h.result);
  const tooLong = $derived(form.scene.length > MAX);
  const ready = $derived(form.scene.trim() && !tooLong && !h.busy);
  const source = $derived(
    !r ? "" : r.provider === "ollama" || r.provider === "llm" ? "Mit deinem lokalen Sprachmodell (Ollama)" : r.kind === "translate" ? "Mit dem lokalen Übersetzer (Opus-MT)" : "Nach festen Regeln, ohne Sprachmodell"
  );
  const needsTranslator = $derived(!!r?.notes.some((n) => /Uebersetz|Übersetz/.test(n)));
</script>

<div class="flex flex-wrap gap-2">
  <Button size="sm" disabled={!ready} onclick={translate}><Icon name="language" size={16} />Übersetzen (DE→EN)</Button>
  <Button size="sm" disabled={!ready} onclick={improve}><Icon name="pen" size={16} />Prompt verbessern</Button>
  {#if h.undo}<Button size="sm" variant="ghost" onclick={undo}><Icon name="undo" size={16} />Früherer Text</Button>{/if}
</div>
{#if tooLong}<Note tone="warn">Für Übersetzen und Verbessern darf die Szene höchstens {MAX} Zeichen lang sein.</Note>{/if}

<div class="flex flex-col gap-2 empty:hidden" aria-live="polite">
  {#if h.busy}
    <div class="flex flex-wrap items-center gap-3">
      <Meter value={null} class="w-24" label="Wird bearbeitet" />
      <span>{h.busy === "translate" ? "Wird übersetzt …" : "Vorschlag wird erstellt …"} <span class="text-muted">Mit Ollama kann das bis zu zwei Minuten dauern.</span></span>
      <Button size="sm" variant="ghost" onclick={stopWaiting}>Nicht warten</Button>
    </div>
  {/if}
  {#if h.error}<Note tone="bad">{h.error}</Note>{/if}
</div>
{#if h.setup}
  <Note tone="warn">Der Übersetzer ist noch nicht eingerichtet. Einrichten unter <a class="underline" href="#/einstellungen">Einstellungen</a>.</Note>
{/if}

{#if r}
  <Card class="flex flex-col gap-4 bg-bg/40 p-4">
    <div>
      <h3 class="font-semibold"><label for="scene-draft">{r.kind === "translate" ? "Übersetzung" : "Verbesserter Prompt"}</label></h3>
      <p class="text-[12.5px] text-muted">{source}. Du kannst den Vorschlag vor dem Übernehmen ändern.</p>
    </div>
    <Textarea id="scene-draft" rows="6" bind:value={h.draft} />
    {#if form.scene !== r.original}
      <Note tone="warn">Du hast die Szene inzwischen geändert. „Übernehmen“ ersetzt auch diese Änderungen.</Note>
    {/if}
    {#if r.changes.length}
      <div><h4 class="mb-1 text-[13px] font-medium text-muted">Geändert</h4><ul class="m-0 max-w-[78ch] list-disc pl-5 [overflow-wrap:anywhere]">{#each r.changes as c}<li class="mt-1 first:mt-0">{c}</li>{/each}</ul></div>
    {:else if r.kind === "assist" && r.improved === r.original.trim()}
      <p class="text-muted">Der Assistent schlägt keine Änderung am Text vor.</p>
    {/if}
    {#if r.notes.length}
      <div>
        <h4 class="mb-1 text-[13px] font-medium text-muted">Hinweise</h4>
        <ul class="m-0 max-w-[78ch] list-disc pl-5 [overflow-wrap:anywhere]">{#each r.notes as n}<li class="mt-1 first:mt-0">{n}</li>{/each}</ul>
        {#if needsTranslator}<p class="mt-1 text-[12.5px]"><a class="underline" href="#/einstellungen">Übersetzer unter Einstellungen prüfen</a></p>{/if}
      </div>
    {/if}
    <details class="group">
      <summary class="cursor-pointer py-1 font-medium hover:text-accent">Zum Vergleich</summary>
      <div class="mt-2 flex flex-col gap-3">
        <div><h4 class="mb-1 text-[13px] font-medium text-muted">Ursprünglicher Text</h4><div class="max-w-[78ch] rounded-xl bg-bg p-3 text-[13.5px] [overflow-wrap:anywhere] whitespace-pre-wrap">{r.original}</div></div>
        {#if r.translated && r.translated !== r.improved}<div><h4 class="mb-1 text-[13px] font-medium text-muted">Reine Übersetzung</h4><div class="max-w-[78ch] rounded-xl bg-bg p-3 text-[13.5px] [overflow-wrap:anywhere] whitespace-pre-wrap">{r.translated}</div></div>{/if}
      </div>
    </details>
    <div class="flex gap-2">
      <Button variant="primary" disabled={!h.draft.trim()} onclick={accept}>Übernehmen</Button>
      <Button onclick={discard}>Verwerfen</Button>
    </div>
  </Card>
{/if}
