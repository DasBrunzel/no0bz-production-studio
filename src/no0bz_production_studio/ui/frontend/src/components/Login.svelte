<script>
  // Anmeldung fuer den Zugriff aus dem Netz (am eigenen Rechner nicht noetig).
  import { post } from "../lib/api.js";
  import Note from "./Note.svelte";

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

<main class="login">
  <form class="stack" onsubmit={submit}>
    <h1>no0bz Production Studio</h1>
    <p class="muted">Anmeldung für den Zugriff aus dem Netzwerk.</p>
    <label class="field"><span>Passwort</span>
      <!-- svelte-ignore a11y_autofocus -->
      <input class="input" type="password" autocomplete="current-password" autofocus bind:value={password} />
    </label>
    {#if error}<Note tone="bad">{error}</Note>{/if}
    <div><button class="btn primary" disabled={busy || !password}>{busy ? "Prüft …" : "Anmelden"}</button></div>
  </form>
</main>

<style>
  .login { display: grid; place-items: center; min-height: 100dvh; padding: 24px; }
  form { width: min(380px, 100%); }
</style>
