<script>
  // Abschnitt im Ergebnis-Detail eines korrigierten Bildes.
  import { api, qs } from "../lib/api.js";
  import { swapOverlay } from "../lib/router.svelte.js";
  import Icon from "./Icon.svelte";
  import FixValues from "./FixValues.svelte";
  import Note from "./Note.svelte";

  let { path, fix, warnings } = $props();
  let original = $state(""); // "" | "ok" | "missing" | Fehlertext

  $effect(() => {
    const source = fix.source;
    original = "";
    api("/api/result?" + qs({ path: source }))
      .then(() => source === fix.source && (original = "ok"))
      .catch((e) => source === fix.source && (original = e.status === 400 ? "missing" : e.message));
  });
</script>

<section>
  <h2>Gesicht korrigiert</h2>
  <p>Gesicht {fix.face_index + 1} nach {fix.title}</p>
  <FixValues {path} {fix} {warnings} />
  <dl class="facts"><dt>Verwendete Referenz</dt><dd class="mono">{fix.ref_file}</dd></dl>
  {#if original === "missing"}
    <Note>Das Original liegt nicht mehr an seinem Platz, vielleicht ist es im Papierkorb. Ein Vergleich ist deshalb nicht möglich.</Note>
  {:else if original && original !== "ok"}
    <Note tone="warn">{original}</Note>
  {:else}
    <div><button type="button" class="btn primary" disabled={original !== "ok"} onclick={() => swapOverlay({ vergleich: fix.source, mit: path })}><Icon name="compare" size={16} />Mit Original vergleichen</button></div>
  {/if}
  <p class="muted small">Die Werte sind nur ein Hinweis: ab 0,50 passt es. Ob das Bild gut ist, entscheidest du.</p>
</section>
