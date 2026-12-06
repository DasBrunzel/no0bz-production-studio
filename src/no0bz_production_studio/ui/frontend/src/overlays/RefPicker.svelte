<script>
  // Auswahl direkt auf der Seite „Erzeugen“.
  import { refImage } from "../lib/api.js";
  import { uniq } from "../lib/labels.js";
  import { store, form, addRef } from "../lib/store.svelte.js";
  import Dialog from "../components/Dialog.svelte";
  import Filter from "../components/Filter.svelte";
  import Icon from "../components/Icon.svelte";
  import More from "../components/More.svelte";

  let { onclose, pose = false } = $props();
  let term = $state("");
  let category = $state("");
  let group = $state("");
  let limit = $state(60);

  const list = $derived(
    store.refs.filter((r) => (!category || r.category === category) && (!group || r.group === group) &&
      `${r.name} ${r.file} ${r.label} ${r.group}`.toLowerCase().includes(term.toLowerCase()))
  );
  const position = (id) => (pose ? (form.poseSource?.id === id ? 0 : -1) : form.refs.findIndex((x) => x.id === id));
  function toggle(r) {
    if (pose) {
      form.poseSource = { id: r.id, name: r.name };
      onclose();
      return;
    }
    const i = position(r.id);
    if (i >= 0) form.refs.splice(i, 1);
    else addRef(r);
  }
</script>

<Dialog wide label={pose ? "Pose-Quelle auswählen" : "Referenzen auswählen"} {onclose}>
  <div class="head">
    <h2>{pose ? "Pose-Quelle auswählen (Foto mit sichtbarer Person)" : "Referenzen auswählen"}</h2>
    <button type="button" class="btn primary" onclick={onclose}>{pose ? "Abbrechen" : `Fertig (${form.refs.length})`}</button>
  </div>
  <div class="row end filters">
    <Filter label="Kategorie" bind:value={category} options={uniq(store.refs.map((r) => r.category))} />
    <Filter label="Gruppe" bind:value={group} options={uniq(store.refs.map((r) => r.group))} />
    <label class="field grow"><span>Suche</span><input class="input" type="search" placeholder="Name, Ordner, Gruppe" bind:value={term} /></label>
  </div>
  <div class="grid pick">
    {#each list.slice(0, limit) as r (r.id)}
      {@const n = position(r.id)}
      <div class="tile" class:selected={n >= 0}>
        <button type="button" class="open" aria-pressed={n >= 0} onclick={() => toggle(r)}>
          <span class="frame">
            <img loading="lazy" src={refImage(r.id)} alt="" />
            {#if n >= 0}<span class="num">{n + 1}</span>{/if}
          </span>
          <span class="caption"><b title={r.name}>{r.name}</b><span class="line muted">{r.label}</span></span>
        </button>
      </div>
    {:else}
      <p class="muted">Keine passende Referenz gefunden.</p>
    {/each}
  </div>
  <More total={list.length} bind:limit step={60} />
</Dialog>

<style>
  .head { position: sticky; top: 0; z-index: 2; display: flex; justify-content: space-between; align-items: center; gap: 12px; margin: -22px -24px 0; padding: 16px 24px; background: var(--surface); }
  .filters { margin-bottom: 16px; }
  .pick { grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); margin-top: 12px; }
  .num { position: absolute; top: 8px; left: 8px; display: grid; place-items: center; min-width: 26px; height: 26px; border-radius: 50%; background: var(--accent); color: var(--on-accent); font-weight: 680; }
  @media (max-width: 760px) {
    .head { margin: -18px -16px 0; padding: 12px 16px; }
    .pick { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
</style>
