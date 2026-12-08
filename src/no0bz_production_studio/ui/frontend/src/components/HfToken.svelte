<script>
  // Optionaler Hugging-Face-Token: hoehere Limits, lizenzpflichtige Modelle. Wird nie zurueck angezeigt.
  import { onMount } from "svelte";
  import { api, explain, put } from "../lib/api.js";
  import { fail, toast } from "../lib/ui.svelte.js";
  import Icon from "./Icon.svelte";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let st = $state.raw(null);
  let error = $state("");
  let busy = $state(false);
  let token = $state("");

  async function load() {
    try {
      st = await api("/api/models/hf-token");
      error = "";
    } catch (e) {
      error = explain(e);
    }
  }
  onMount(load);

  async function save(e) {
    e.preventDefault();
    busy = true;
    try {
      st = await put("/api/models/hf-token", { token: token.trim() });
      token = "";
      toast("Token gespeichert.");
    } catch (err) {
      fail(err);
    }
    busy = false;
  }
  async function remove() {
    busy = true;
    try {
      st = await api("/api/models/hf-token", { method: "DELETE" });
      toast("Token entfernt.");
    } catch (err) {
      fail(err);
    }
    busy = false;
  }
</script>

<div class="stack">
  <h3>Hugging-Face-Token</h3>
  {#if error}
    <Note tone="warn">{error}</Note>
  {:else if st}
    <div class="row">
      {#if st.set}
        <Mark icon="check" tone="ok" label={`Token vorhanden (${st.hint}${st.source === "env" ? ", aus Umgebungsvariable" : ""})`} />
      {:else}
        <Mark icon="minus" tone="warn" label="Kein Token eingetragen" />
      {/if}
    </div>
    <p class="muted small">
      Mit Token gelten höhere Limits bei Hugging Face, und Modelle mit Lizenzabfrage lassen sich laden (die Lizenz musst du vorher auf huggingface.co annehmen).
      Erstelle unter <span class="mono">huggingface.co/settings/tokens</span> einen Token mit Leserechten („Read“).
      Er liegt nur auf diesem Rechner in <span class="mono">config/hf_token.local.json</span>, wird nicht eingecheckt und nur an huggingface.co gesendet.
    </p>
    <form class="row end" onsubmit={save}>
      <label class="field grow"><span>{st.set ? "Neuen Token eintragen" : "Token"}</span>
        <input class="input mono" type="password" autocomplete="off" spellcheck="false" autocapitalize="off" placeholder="hf_…" bind:value={token} />
      </label>
      <button class="btn" disabled={busy || !token.trim()}>Speichern</button>
      {#if st.set && st.source === "file"}
        <button type="button" class="btn quiet" disabled={busy} onclick={remove}><Icon name="trash" size={16} />Entfernen</button>
      {/if}
    </form>
  {:else}
    <p class="muted">Wird geladen …</p>
  {/if}
</div>

<style>
  .grow { flex: 1; min-width: 220px; }
</style>
