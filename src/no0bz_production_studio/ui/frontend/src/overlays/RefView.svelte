<script>
  // Bilder, die nicht direkt in einem Kartenordner liegen (z. B. lose oder tief verschachtelt).
  import { refImage } from "../lib/api.js";
  import { baseName, originLabel } from "../lib/labels.js";
  import { viewerKeys } from "../lib/keys.js";
  import { closeOverlay } from "../lib/router.svelte.js";
  import { trashRefs } from "../lib/trash.js";
  import { store, addRef } from "../lib/store.svelte.js";
  import Icon from "../components/Icon.svelte";
  import Stage from "../components/Stage.svelte";
  import Viewer from "../components/Viewer.svelte";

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
    <section>
      <dl class="facts">
        <dt>Ordner</dt><dd>{r.label}</dd>
        <dt>Datei</dt><dd class="mono">{baseName(r.id)}</dd>
        <dt>Kategorie</dt><dd>{r.category}</dd>
        {#if originLabel(r.origin)}<dt>Herkunft</dt><dd>{originLabel(r.origin)}</dd>{/if}
        {#if r.group}<dt>Gruppe</dt><dd>{r.group}</dd>{/if}
      </dl>
      <div><button type="button" class="btn primary" onclick={() => addRef(r)}><Icon name="plus" />Zur Szene</button></div>
      <p class="muted small">Dieses Bild liegt nicht direkt in einem Kartenordner und hat deshalb keine Karte.</p>
    </section>
    <section>
      <div><button type="button" class="btn danger" disabled={trashing} onclick={trash}><Icon name="trash" size={16} />In den Papierkorb</button></div>
    </section>
  {:else}
    <section><p class="muted">Diese Referenz gibt es nicht mehr.</p></section>
  {/if}
</Viewer>
