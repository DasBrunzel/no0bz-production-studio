<script>
  // Optionaler Hugging-Face-Token: hoehere Limits, lizenzpflichtige Modelle. Wird nie zurueck angezeigt.
  import { onMount } from "svelte";
  import { api, explain, put } from "@lib/api.js";
  import { fail, toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";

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

<div class="flex flex-col gap-3">
  <h3 class="text-[15px] font-semibold">Hugging-Face-Token</h3>
  {#if error}
    <Note tone="warn">{error}</Note>
  {:else if st}
    <div>
      {#if st.set}
        <Mark icon="check" tone="ok" label={`Token vorhanden (${st.hint}${st.source === "env" ? ", aus Umgebungsvariable" : ""})`} />
      {:else}
        <Mark icon="minus" tone="warn" label="Kein Token eingetragen" />
      {/if}
    </div>
    <p class="text-[12.5px] text-muted">
      Mit Token gelten höhere Limits bei Hugging Face, und Modelle mit Lizenzabfrage lassen sich laden (die Lizenz musst du vorher auf huggingface.co annehmen).
      Erstelle unter <span class="font-mono">huggingface.co/settings/tokens</span> einen Token mit Leserechten („Read“).
      Er liegt nur auf diesem Rechner in <span class="font-mono">config/hf_token.local.json</span>, wird nicht eingecheckt und nur an huggingface.co gesendet.
    </p>
    <form class="flex flex-wrap items-end gap-2" onsubmit={save}>
      <Field label={st.set ? "Neuen Token eintragen" : "Token"} class="min-w-56 flex-1">
        <Input class="font-mono" type="password" autocomplete="off" spellcheck="false" autocapitalize="off" placeholder="hf_…" bind:value={token} />
      </Field>
      <Button type="submit" disabled={busy || !token.trim()}>Speichern</Button>
      {#if st.set && st.source === "file"}
        <Button variant="ghost" disabled={busy} onclick={remove}><Icon name="trash" size={16} />Entfernen</Button>
      {/if}
    </form>
  {:else}
    <p class="text-muted">Wird geladen …</p>
  {/if}
</div>
