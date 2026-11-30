<script>
  // Aehnlichkeit vorher und nachher, mit deutlicher Warnung.
  import { checkPlace, fixProblem, places } from "../lib/facefix.svelte.js";
  import { similarity } from "../lib/labels.js";
  import Icon from "./Icon.svelte";
  import Mark from "./Mark.svelte";
  import Note from "./Note.svelte";

  let { path, fix, warnings = [] } = $props();
  const problem = $derived(fixProblem(fix, warnings, places[path]));
  const place = $derived(fix.after ? places[path] || "pending" : "ok");
  $effect(() => {
    checkPlace(path, fix);
  });
  const rows = $derived([["Zum Referenzbild", "to_ref"], ["Bestes Kartenbild", "max"]]);
</script>

{#if problem}<div class="problem"><Note tone={problem.tone}>{problem.text}</Note></div>{/if}
<dl class="facts">
  {#each rows as [label, k]}
    <dt>{label}</dt>
    <dd class="change">
      <Mark {...similarity(fix.before?.[k])} />
      <span class="arrow"><Icon name="right" size={13} /><span class="sr">danach</span></span>
      {#if place === "pending"}<span class="muted">wird geprüft …</span>{:else if place === "wrong"}<Mark icon="minus" label="nicht messbar" />{:else}<Mark {...similarity(fix.after?.[k])} />{/if}
    </dd>
  {/each}
</dl>
{#if place === "unknown"}<Note tone="warn">Es ließ sich nicht prüfen, ob der Wert danach wirklich zum korrigierten Gesicht gehört, zum Beispiel weil das Original fehlt. Prüfe das im Bild.</Note>{/if}

<style>
  .problem { padding: 10px 12px; border: 1px solid var(--bad); border-radius: var(--r); background: color-mix(in srgb, var(--bad) 9%, transparent); font-weight: 560; }
  .change { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; white-space: normal; }
  .arrow { display: inline-flex; color: var(--muted); }
</style>
