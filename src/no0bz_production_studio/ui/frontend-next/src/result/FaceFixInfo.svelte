<script>
  // Abschnitt im Ergebnis-Detail eines korrigierten Bildes. Der Vergleich mit dem Original oeffnet vorerst in der bisherigen Oberflaeche.
  import { api, qs } from "@lib/api.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Facts from "../ui/Facts.svelte";
  import Note from "../ui/Note.svelte";
  import Section from "../ui/Section.svelte";
  import FixValues from "./FixValues.svelte";
  let { path, fix, warnings } = $props();
  let original = $state(""); // "" | "ok" | "missing" | Fehlertext
  $effect(() => {
    const source = fix.source;
    original = "";
    api("/api/result?" + qs({ path: source }))
      .then(() => source === fix.source && (original = "ok"))
      .catch((e) => source === fix.source && (original = e.status === 400 ? "missing" : e.message));
  });
  const compare = $derived(`../#/galerie?${qs({ vergleich: fix.source, mit: path })}`);
</script>

<Section title="Gesicht korrigiert">
  <p>Gesicht {fix.face_index + 1} nach {fix.title}</p>
  <FixValues {path} {fix} {warnings} />
  <Facts><dt>Verwendete Referenz</dt><dd class="font-mono text-[12.5px]">{fix.ref_file}</dd></Facts>
  {#if original === "missing"}
    <Note>Das Original liegt nicht mehr an seinem Platz, vielleicht ist es im Papierkorb. Ein Vergleich ist deshalb nicht möglich.</Note>
  {:else if original && original !== "ok"}
    <Note tone="warn">{original}</Note>
  {:else}
    <div><Button variant="primary" href={compare} aria-disabled={original !== "ok"}><Icon name="compare" size={16} />Mit Original vergleichen</Button></div>
    <p class="text-[12.5px] text-muted">Der Vergleich öffnet vorerst in der bisherigen Oberfläche.</p>
  {/if}
  <p class="text-[12.5px] text-muted">Die Werte sind nur ein Hinweis: ab 0,50 passt es. Ob das Bild gut ist, entscheidest du.</p>
</Section>
