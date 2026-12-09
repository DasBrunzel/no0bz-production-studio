<script>
  // Bilder, die nicht direkt in einem Kartenordner liegen (z. B. lose oder tief verschachtelt).
  import { refImage } from "@lib/api.js";
  import { baseName, originLabel } from "@lib/labels.js";
  import { viewerKeys } from "@lib/keys.js";
  import { closeOverlay } from "@lib/router.svelte.js";
  import { trashRefs } from "@lib/trash.js";
  import { store, addRef } from "@lib/store.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  import Button from "../ui/Button.svelte";
  import Facts from "../ui/Facts.svelte";
  import Section from "../ui/Section.svelte";
  import Stage from "../ui/Stage.svelte";
  import Viewer from "../ui/Viewer.svelte";

  let { id } = $props();
  let zoomed = $state(false);
  let trashing = $state(false);

  async function trash() {
    trashing = true;
    if (await trashRefs([id])) await closeOverlay();
    trashing = false;
  }
  const keys = (e) => viewerKeys(e, { zoomed, prev() {}, next() {}, toggleZoom: () => (zoomed = !zoomed) });
  const r = $derived(store.refs.find((x) => x.id === id));
</script>

{#snippet stage()}<Stage src={refImage(id, true)} alt={r?.name || baseName(id)} bind:zoomed />{/snippet}

<Viewer label="Referenz" title={r?.name || baseName(id)} onclose={closeOverlay} onkeydown={keys} {stage}>
  {#if r}
    <Section>
      <Facts>
        <dt>Ordner</dt><dd>{r.label}</dd>
        <dt>Datei</dt><dd class="font-mono text-[12.5px]">{baseName(r.id)}</dd>
        <dt>Kategorie</dt><dd>{r.category}</dd>
        {#if originLabel(r.origin)}<dt>Herkunft</dt><dd>{originLabel(r.origin)}</dd>{/if}
        {#if r.group}<dt>Gruppe</dt><dd>{r.group}</dd>{/if}
      </Facts>
      <div><Button variant="primary" onclick={() => addRef(r)}><Icon name="plus" size={16} />Zur Szene</Button></div>
      <p class="text-[12.5px] text-muted">Dieses Bild liegt nicht direkt in einem Kartenordner und hat deshalb keine Karte.</p>
    </Section>
    <Section>
      <div><Button variant="danger" disabled={trashing} onclick={trash}><Icon name="trash" size={16} />In den Papierkorb</Button></div>
    </Section>
  {:else}
    <Section><p class="text-muted">Diese Referenz gibt es nicht mehr.</p></Section>
  {/if}
</Viewer>
