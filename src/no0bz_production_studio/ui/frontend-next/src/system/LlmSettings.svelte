<script>
  // Optionales Sprachmodell ueber einen lokalen Ollama-Server.
  import { onMount } from "svelte";
  import { api, explain, put } from "@lib/api.js";
  import { fail, toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  import Segmented from "../ui/Segmented.svelte";
  import Select from "../ui/Select.svelte";

  let s = $state.raw(null);
  let error = $state("");
  let busy = $state(false);
  let provider = $state("none");
  let url = $state("");

  /** Nur der eigene Rechner: den ganzen Host pruefen, nicht nur den Anfang der Adresse. */
  function isLocal(text) {
    try {
      const u = new URL(text.trim());
      return u.protocol === "http:" && ["127.0.0.1", "localhost"].includes(u.hostname) && !u.username && !u.password && u.pathname === "/" && !u.search && !u.hash;
    } catch {
      return false;
    }
  }
  const local = $derived(isLocal(url));
  const changed = $derived(!!s && (provider !== s.provider || (provider === "ollama" && !s.from_config && url.trim() !== s.url)));
  const models = $derived(s ? [...new Set([...(s.model ? [s.model] : []), ...s.models])] : []);
  // Ollama-Modelle mit „cloud“ im Tag rechnen auf fremden Servern.
  const isCloud = (m) => /[:-]cloud$/i.test(m);

  async function load() {
    busy = true;
    try {
      s = await api("/api/llm/status");
      provider = s.provider;
      url = s.url;
      error = "";
    } catch (e) {
      error = explain(e);
    }
    busy = false;
  }
  onMount(load);

  async function save(fields, message) {
    busy = true;
    try {
      await put("/api/settings", fields);
      toast(message);
      await load();
    } catch (e) {
      fail(e);
    }
    busy = false;
  }
  function submit(e) {
    e.preventDefault();
    if (provider === "none") save({ llm_provider: "none" }, "Sprachmodell ausgeschaltet.");
    else if (s.from_config) save({ llm_provider: "ollama" }, "Ollama-Verbindung gespeichert.");
    else if (local) save({ llm_provider: "ollama", ollama_url: url.trim() }, "Ollama-Verbindung gespeichert.");
  }
  function chooseVision(e) {
    const model = e.currentTarget.value;
    e.currentTarget.value = s.qc_vision_model || "";
    save({ qc_vision_model: model }, model ? `Bildprüfung mit „${model}“ gespeichert.` : "Bildprüfung ohne Bildmodell.");
  }
  function chooseModel(e) {
    const model = e.currentTarget.value;
    e.currentTarget.value = s.model; // zeigt immer den gespeicherten Stand
    save({ ollama_model: model }, model ? `Modell „${model}“ gespeichert.` : "Kein Modell mehr gewählt.");
  }
  const small = "text-[12.5px] text-muted";
</script>

<div class="flex flex-col gap-4">
  {#if error}
    <Note tone="warn">{error}</Note>
    <div><Button disabled={busy} onclick={load}><Icon name="reload" size={16} />Erneut laden</Button></div>
  {:else if !s}
    <p class="text-muted">Wird geladen …</p>
  {:else}
    <form class="flex flex-col gap-3" onsubmit={submit}>
      <Segmented label="Sprachmodell" hideLabel value={provider} onchange={(v) => (provider = v)} options={[["none", "Aus"], ["ollama", "Ollama"]]} />
      {#if provider === "ollama"}
        {#if s.from_config}
          <p class={small}>Adresse aus <span class="font-mono">config/local.toml</span> (Abschnitt <span class="font-mono">[ollama]</span>): <span class="font-mono">{s.url}</span></p>
          {#if s.error}<Note tone="bad">{s.error}</Note>{/if}
        {:else}
          <Field label="Adresse">
            <Input class="font-mono" spellcheck="false" autocapitalize="off" placeholder="http://127.0.0.1:11434" bind:value={url} />
          </Field>
          {#if !local}<Note tone="bad">Hier ist nur dein eigener Rechner erlaubt, zum Beispiel http://127.0.0.1:11434. Ein Ollama-Server im eigenen Netz (auch Tailscale) wird in <span class="font-mono">config/local.toml</span> unter <span class="font-mono">[ollama] url</span> eingetragen; Szenentexte gehen dann an diesen Rechner.</Note>{/if}
        {/if}
      {/if}
      {#if changed}<div><Button type="submit" variant="primary" disabled={busy || (provider === "ollama" && !s.from_config && !local)}>Speichern</Button></div>{/if}
    </form>

    {#if s.provider === "ollama" && provider === "ollama"}
      <div class="flex flex-wrap items-center gap-2">
        {#if s.reachable}<Mark icon="check" tone="ok" label="Ollama ist erreichbar" />{:else}<Mark icon="alert" tone="warn" label="Ollama antwortet nicht" />{/if}
        <Button variant="ghost" size="sm" disabled={busy} onclick={load}><Icon name="reload" size={16} />{busy ? "Prüft …" : "Erneut prüfen"}</Button>
      </div>
      {#if !s.reachable}
        <p class={small}>Ollama läuft getrennt vom Studio. Starte es mit <span class="font-mono">ollama serve</span> und prüfe dann erneut.</p>
      {/if}
      <Field label="Modell">
        <Select value={s.model} disabled={busy || !models.length} onchange={chooseModel}>
          <option value="">Kein Modell gewählt</option>
          {#each models as m (m)}<option value={m}>{m}{isCloud(m) ? " (Cloud)" : s.reachable && !s.models.includes(m) ? " (nicht installiert)" : ""}</option>{/each}
        </Select>
      </Field>
      {#if isCloud(s.model)}
        <Note tone="warn">Das ist ein Cloud-Modell. Deine Szenentexte verlassen damit deinen Rechner.</Note>
      {:else if !s.model}
        <p class={small}>{s.reachable && !s.models.length ? "Ollama hat noch keine Modelle installiert." : "Ohne Modell benutzt das Studio Ollama nicht."}</p>
      {/if}
    {/if}

    <div class="flex flex-col gap-3">
      <Field label="Bildmodell für die Textprüfung (optional, lokaler Ollama)">
        <Select value={s.qc_vision_model || ""} disabled={busy || (!s.vision_models.length && !s.qc_vision_model)} onchange={chooseVision}>
          <option value="">Keines (Tesseract)</option>
          {#each [...new Set([...(s.qc_vision_model ? [s.qc_vision_model] : []), ...s.vision_models])] as m (m)}<option value={m}>{m}{s.vision_reachable && !s.vision_models.includes(m) ? " (nicht installiert)" : ""}</option>{/each}
        </Select>
      </Field>
      <p class={small}>{#if !s.vision_reachable}Der lokale Ollama (<span class="font-mono">{s.vision_url}</span>) antwortet nicht: <span class="font-mono">ollama serve</span> starten. {/if}Ein Modell mit Bildverständnis (z. B. <span class="font-mono">qwen3-vl:4b</span>) findet Schrift auf Schildern und Einzelbuchstaben besser als Tesseract, braucht aber 2 bis 17 Sekunden je Bild und rund 4 GB Grafikspeicher. Das Modell bleibt 10 Minuten geladen und wird beim Start eines ComfyUI-Auftrags automatisch entladen; ComfyUI nicht gleichzeitig mit einer laufenden Prüfung benutzen. Die Bilder gehen nur an diesen Rechner.</p>
    </div>
  {/if}
</div>
