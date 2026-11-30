<script>
  import Dialog from "./Dialog.svelte";
  let { ask } = $props();
  // svelte-ignore state_referenced_locally
  let value = $state(ask.input?.value ?? "");
  const submit = (e) => {
    e.preventDefault();
    if (ask.input && !value.trim()) return;
    ask.resolve(ask.input ? value.trim() : true);
  };
</script>

<Dialog label={ask.title} onclose={() => ask.resolve(null)}>
  <form class="stack" onsubmit={submit}>
    <h2>{ask.title}</h2>
    {#if ask.text}<p class="muted">{ask.text}</p>{/if}
    {#if ask.input}
      <label class="field">
        <span>{ask.input.label}</span>
        <!-- svelte-ignore a11y_autofocus -->
        <input class="input" bind:value autofocus />
        {#if ask.input.hint}<small class="muted">{ask.input.hint}</small>{/if}
      </label>
    {/if}
    <div class="row buttons">
      <!-- svelte-ignore a11y_autofocus -->
      <button type="button" class="btn" autofocus={!ask.input} onclick={() => ask.resolve(null)}>{ask.cancel ?? "Abbrechen"}</button>
      <button class="btn {ask.danger ? 'danger' : 'primary'}" disabled={!!ask.input && !value.trim()}>{ask.confirm}</button>
    </div>
  </form>
</Dialog>

<style>
  .buttons { justify-content: flex-end; margin-top: 6px; }
</style>
