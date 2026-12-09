<script>
  import { onMount } from "svelte";
  import { api, explain, post } from "@lib/api.js";
  import { store, refreshStatus } from "@lib/store.svelte.js";
  import { ask, fail, toast } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Facts from "../ui/Facts.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";

  const STATES = {
    stopped: { icon: "minus", tone: "", label: "Gestoppt" },
    starting: { icon: "pending", tone: "warn", label: "Startet …" },
    running: { icon: "check", tone: "ok", label: "Läuft" },
    stopping: { icon: "pending", tone: "warn", label: "Wird beendet …" },
    external: { icon: "check", tone: "ok", label: "Läuft, aber nicht vom Studio gestartet" },
  };

  let c = $state.raw(null);
  let error = $state("");
  let sending = $state(false);
  let args = $state(null); // null = Einstellungen nicht geladen, dann entscheidet der Server
  const busy = $derived(store.info.busy || store.job.state === "running");
  const info = $derived(store.info.comfy);
  const status = $derived(c ? STATES[c.state] || { icon: "pending", tone: "", label: c.state } : null);

  async function load() {
    try {
      const before = c?.state;
      c = await api("/api/comfy");
      error = "";
      if (before !== undefined && before !== c.state) refreshStatus();
    } catch (e) {
      error = explain(e);
    }
  }
  onMount(() => {
    let timer;
    let stopped = false;
    const loop = async () => {
      if (!document.hidden) await load();
      if (!stopped) timer = setTimeout(loop, error ? 5000 : c?.state === "starting" || c?.state === "stopping" ? 1000 : 3000);
    };
    loop();
    api("/api/settings").then((s) => (args = s.comfy_extra_args || "")).catch(() => {});
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  });

  async function send(url, body, message) {
    sending = true;
    try {
      await post(url, body);
      toast(message);
    } catch (e) {
      fail(e);
    }
    await load();
    sending = false;
  }
  const start = (e) => {
    e.preventDefault();
    send("/api/comfy/start", args == null ? {} : { extra_args: args.trim() }, "ComfyUI wird gestartet.");
  };
  async function stop() {
    const ok = await ask({
      title: "ComfyUI beenden?",
      text: "Für neue Bilder musst du ComfyUI danach wieder starten.",
      confirm: "Beenden",
      danger: true,
    });
    if (ok) send("/api/comfy/stop", {}, "ComfyUI wird beendet.");
  }
</script>

<div class="flex flex-col gap-4">
  <h2 class="text-lg font-semibold tracking-tight">ComfyUI</h2>
  {#if error}<Note tone="warn">{error}</Note>{/if}
  {#if status}<div><Mark {...status} /></div>{/if}
  {#if c?.error}<Note tone="bad">{c.error}</Note>{/if}
  <Facts>
    <dt>Adresse</dt><dd class="font-mono text-[12.5px]">{c?.url || store.info.comfy_url}</dd>
    {#if info.ok}
      <dt>Version</dt><dd>{info.version}</dd>
      <dt>Grafikkarte</dt><dd>{info.gpu}</dd>
      <dt>Freier VRAM</dt><dd>{info.vram_free_mib.toLocaleString("de-DE")} MiB</dd>
    {/if}
    {#if c?.started_at}<dt>Gestartet</dt><dd>{new Date(c.started_at).toLocaleString("de-DE", { dateStyle: "medium", timeStyle: "short" })}</dd>{/if}
    {#if c?.pid}<dt>Prozess</dt><dd class="font-mono text-[12.5px]">{c.pid}</dd>{/if}
  </Facts>
  {#if !c && !info.ok}<Note tone="bad">{info.error}</Note>{/if}

  {#if c}
    {#if c.state === "stopped"}
      <form class="flex flex-wrap items-end gap-2" onsubmit={start}>
        {#if args != null}
          <Field label="Startparameter (optional)" class="min-w-52 flex-1">
            <Input class="font-mono" placeholder="--lowvram" spellcheck="false" autocapitalize="off" bind:value={args} />
          </Field>
        {/if}
        <Button type="submit" variant="primary" disabled={sending}><Icon name="play" size={16} />ComfyUI starten</Button>
      </form>
    {:else}
      <div><Button disabled={sending || busy || c.state === "external" || c.state === "stopping"} onclick={stop}><Icon name="stop" size={16} />ComfyUI beenden</Button></div>
      {#if busy && c.state !== "external"}<p class="text-[12.5px] text-muted">Während eines Auftrags lässt sich ComfyUI nicht beenden.</p>{/if}
      {#if c.state === "external"}<p class="text-[12.5px] text-muted">Beende es dort, wo du es gestartet hast. Seine Ausgabe steht nicht in der Konsole, und beim Erzeugen gibt es keine Live-Vorschau.</p>{/if}
    {/if}
  {/if}
</div>
