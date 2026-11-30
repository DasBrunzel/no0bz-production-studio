<script>
  // Erst pruefen, dann den Text exakt eintippen. Ohne „phrase“ entfaellt die zweite Stufe.
  import Dialog from "./Dialog.svelte";
  import Note from "./Note.svelte";

  // check(): Fehlertext, wenn sich seit der Anzeige etwas geaendert hat, sonst "".
  // action(): fuehrt aus, wirft bei Fehlern.
  let { title, phrase = "", confirm, final = false, check, action, ondone, onclose, children } = $props();
  let step = $state(1);
  let typed = $state("");
  let busy = $state(false);
  let error = $state("");
  let input = $state();

  $effect(() => {
    if (step === 2) input?.focus();
  });

  async function run(e) {
    e.preventDefault();
    // Enter loest im Formular auch ohne Knopf aus
    if (busy || (phrase && (step !== 2 || typed !== phrase))) return;
    busy = true;
    error = "";
    try {
      const changed = await check();
      if (changed) {
        error = changed;
        step = 1;
        typed = "";
      } else {
        await action(typed);
        ondone();
        return;
      }
    } catch (err) {
      error = err.message;
      step = 1; // Angaben neu pruefen
      typed = "";
    }
    busy = false;
  }
  const close = () => !busy && onclose();
</script>

<Dialog wide={step === 1} label={title} onclose={close}>
  <form class="stack" onsubmit={run}>
    <div>
      {#if phrase}<p class="muted small">Schritt {step} von 2</p>{/if}
      <h2>{title}</h2>
    </div>
    {#if step === 1}
      {@render children()}
      {#if error}<Note tone="bad">{error}</Note>{/if}
      <div class="row buttons">
        <!-- svelte-ignore a11y_autofocus -->
        <button type="button" class="btn" autofocus disabled={busy} onclick={close}>Abbrechen</button>
        {#if phrase}
          <button type="button" class="btn danger" onclick={() => { step = 2; error = ""; }}>Weiter</button>
        {:else}
          <button type="button" class="btn danger" disabled={busy} onclick={run}>{busy ? "Wird ausgeführt …" : confirm}</button>
        {/if}
      </div>
    {:else}
      {#if final}<Note tone="bad">Das lässt sich nicht rückgängig machen.</Note>{/if}
      <label class="field">
        <span>Tippe zur Bestätigung genau diesen Text ein:</span>
        <b class="mono phrase">{phrase}</b>
        <input class="input mono" autocomplete="off" autocapitalize="off" spellcheck="false" disabled={busy} bind:this={input} bind:value={typed} />
      </label>
      {#if error}<Note tone="bad">{error}</Note>{/if}
      <div class="row buttons">
        <button type="button" class="btn" disabled={busy} onclick={close}>Abbrechen</button>
        <button class="btn danger" disabled={busy || typed !== phrase}>{busy ? "Wird ausgeführt …" : confirm}</button>
      </div>
    {/if}
  </form>
</Dialog>

<style>
  /* Bleibt sichtbar: Der Fokus auf „Abbrechen“ darf die Ordnerliste nicht aus dem Bild schieben. */
  .buttons { position: sticky; bottom: -1px; justify-content: flex-end; margin: 0 -24px -22px; padding: 12px 24px; border-top: 1px solid var(--line); background: var(--surface); }
  .phrase { font-size: 15px; user-select: none; }
  @media (max-width: 760px) { .buttons { margin: 0 -16px -18px; padding: 12px 16px; } }
</style>
