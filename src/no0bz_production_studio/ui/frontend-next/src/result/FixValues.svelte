<script>
  // Aehnlichkeit vorher und nachher, mit deutlicher Warnung.
  import { checkPlace, fixProblem, places } from "@lib/facefix.svelte.js";
  import { similarity } from "@lib/labels.js";
  import Icon from "@old/components/Icon.svelte";
  import Facts from "../ui/Facts.svelte";
  import Mark from "../ui/Mark.svelte";
  import Note from "../ui/Note.svelte";
  let { path, fix, warnings = [] } = $props();
  const problem = $derived(fixProblem(fix, warnings, places[path]));
  const place = $derived(fix.after ? places[path] || "pending" : "ok");
  $effect(() => {
    checkPlace(path, fix);
  });
  const rows = [["Zum Referenzbild", "to_ref"], ["Bestes Kartenbild", "max"]];
</script>

{#if problem}<div class="rounded-xl border border-bad bg-bad/10 p-3 font-medium"><Note tone={problem.tone}>{problem.text}</Note></div>{/if}
<Facts>
  {#each rows as [label, k]}
    <dt>{label}</dt>
    <dd class="flex flex-wrap items-center gap-x-2 gap-y-1 !whitespace-normal">
      <Mark {...similarity(fix.before?.[k])} />
      <span class="inline-flex text-muted"><Icon name="right" size={13} /><span class="sr-only">danach</span></span>
      {#if place === "pending"}<span class="text-muted">wird geprüft …</span>{:else if place === "wrong"}<Mark icon="minus" label="nicht messbar" />{:else}<Mark {...similarity(fix.after?.[k])} />{/if}
    </dd>
  {/each}
</Facts>
{#if place === "unknown"}<Note tone="warn">Es ließ sich nicht prüfen, ob der Wert danach wirklich zum korrigierten Gesicht gehört, zum Beispiel weil das Original fehlt. Prüfe das im Bild.</Note>{/if}
