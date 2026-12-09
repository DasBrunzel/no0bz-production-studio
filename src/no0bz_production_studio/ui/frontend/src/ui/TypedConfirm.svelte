<script>
  // Erst pruefen, dann den Text exakt eintippen. Ohne „phrase“ entfaellt die zweite Stufe.
  import Button from "./Button.svelte";
  import Dialog from "./Dialog.svelte";
  import Field from "./Field.svelte";
  import Input from "./Input.svelte";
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
    if (step === 2) input?.querySelector("input")?.focus();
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
  <form class="flex flex-col gap-4" onsubmit={run}>
    <div>
      {#if phrase}<p class="text-[12.5px] text-muted">Schritt {step} von 2</p>{/if}
      <h2 class="text-lg font-semibold tracking-tight">{title}</h2>
    </div>
    {#if step === 1}
      {@render children()}
      {#if error}<Note tone="bad">{error}</Note>{/if}
      <div class="sticky -bottom-px -mx-6 -mb-5 flex justify-end gap-2 border-t border-line bg-surface px-6 py-3 max-md:-mx-4 max-md:px-4">
        <!-- svelte-ignore a11y_autofocus -->
        <Button autofocus disabled={busy} onclick={close}>Abbrechen</Button>
        {#if phrase}
          <Button variant="danger" onclick={() => { step = 2; error = ""; }}>Weiter</Button>
        {:else}
          <Button variant="danger" disabled={busy} onclick={run}>{busy ? "Wird ausgeführt …" : confirm}</Button>
        {/if}
      </div>
    {:else}
      {#if final}<Note tone="bad">Das lässt sich nicht rückgängig machen.</Note>{/if}
      <Field label="Tippe zur Bestätigung genau diesen Text ein:">
        <b class="font-mono text-[15px] select-none">{phrase}</b>
        <span bind:this={input}><Input class="font-mono" autocomplete="off" autocapitalize="off" spellcheck="false" disabled={busy} bind:value={typed} /></span>
      </Field>
      {#if error}<Note tone="bad">{error}</Note>{/if}
      <div class="flex justify-end gap-2">
        <Button disabled={busy} onclick={close}>Abbrechen</Button>
        <Button type="submit" variant="danger" disabled={busy || typed !== phrase}>{busy ? "Wird ausgeführt …" : confirm}</Button>
      </div>
    {/if}
  </form>
</Dialog>
