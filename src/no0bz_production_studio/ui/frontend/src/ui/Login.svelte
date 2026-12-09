<script>
  // Anmeldung fuer den Zugriff aus dem Netz (am eigenen Rechner nicht noetig).
  import { post } from "@lib/api.js";
  import Button from "./Button.svelte";
  let { onok } = $props();
  let password = $state("");
  let error = $state("");
  let busy = $state(false);
  async function submit(e) {
    e.preventDefault();
    busy = true;
    error = "";
    try {
      await post("/api/auth/login", { password });
      password = "";
      onok();
    } catch (err) {
      error = err.message;
    }
    busy = false;
  }
</script>

<main class="grid min-h-dvh place-items-center p-6">
  <form class="flex w-[min(380px,100%)] animate-[rise_300ms_var(--ease-out-soft)] flex-col gap-4 rounded-2xl border border-line bg-surface p-8 shadow-glow" onsubmit={submit}>
    <div>
      <h1 class="text-2xl font-semibold tracking-tight"><span class="text-accent">no0bz</span> Production Studio</h1>
      <p class="mt-1 text-muted">Anmeldung für den Zugriff aus dem Netzwerk.</p>
    </div>
    <label class="flex flex-col gap-1.5">
      <span class="text-[13px] text-muted">Passwort</span>
      <!-- svelte-ignore a11y_autofocus -->
      <input class="h-10 rounded-xl border border-line-strong bg-bg px-3" type="password" autocomplete="current-password" autofocus bind:value={password} />
    </label>
    {#if error}<p class="text-bad">{error}</p>{/if}
    <Button type="submit" variant="primary" disabled={busy || !password}>{busy ? "Prüft …" : "Anmelden"}</Button>
  </form>
</main>
