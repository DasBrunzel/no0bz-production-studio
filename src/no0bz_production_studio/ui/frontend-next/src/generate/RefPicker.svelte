<script>
  // Auswahl der Referenzen (oder der Pose-Quelle) direkt auf der Seite „Erzeugen“.
  import { refImage } from "@lib/api.js";
  import { uniq } from "@lib/labels.js";
  import { store, form, addRef } from "@lib/store.svelte.js";
  import Button from "../ui/Button.svelte";
  import Dialog from "../ui/Dialog.svelte";
  import Field from "../ui/Field.svelte";
  import Input from "../ui/Input.svelte";
  import Select from "../ui/Select.svelte";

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
  <div class="sticky -top-5 z-10 -mx-5 -mt-5 mb-4 flex items-center justify-between gap-3 bg-raised/95 px-5 py-4 backdrop-blur sm:-top-6 sm:-mx-6 sm:-mt-6 sm:px-6">
    <h2 class="text-lg font-semibold tracking-tight">{pose ? "Pose-Quelle auswählen (Foto mit sichtbarer Person)" : "Referenzen auswählen"}</h2>
    <Button variant="primary" onclick={onclose}>{pose ? "Abbrechen" : `Fertig (${form.refs.length})`}</Button>
  </div>
  <div class="mb-4 flex flex-wrap items-end gap-3">
    <Field label="Kategorie" class="w-40"><Select bind:value={category}><option value="">Alle</option>{#each uniq(store.refs.map((r) => r.category)) as o (o)}<option value={o}>{o}</option>{/each}</Select></Field>
    <Field label="Gruppe" class="w-40"><Select bind:value={group}><option value="">Alle</option>{#each uniq(store.refs.map((r) => r.group)) as o (o)}<option value={o}>{o}</option>{/each}</Select></Field>
    <Field label="Suche" class="min-w-44 flex-1"><Input type="search" placeholder="Name, Ordner, Gruppe" bind:value={term} /></Field>
  </div>
  <div class="grid grid-cols-2 gap-3 sm:grid-cols-[repeat(auto-fill,minmax(150px,1fr))]">
    {#each list.slice(0, limit) as r (r.id)}
      {@const n = position(r.id)}
      <button type="button" aria-pressed={n >= 0} class="group flex min-w-0 flex-col gap-2 rounded-2xl p-0 text-left" onclick={() => toggle(r)}>
        <span class="relative block aspect-square overflow-hidden rounded-2xl border bg-mat transition-[border-color,box-shadow] duration-150 {n >= 0 ? 'border-accent shadow-[0_0_0_2px_var(--accent)]' : 'border-line group-hover:border-line-strong'}">
          <img loading="lazy" src={refImage(r.id)} alt="" class="size-full object-contain" />
          {#if n >= 0}<span class="absolute top-2 left-2 grid size-6 place-items-center rounded-full bg-accent text-xs font-bold text-on-accent">{n + 1}</span>{/if}
        </span>
        <span class="flex min-w-0 flex-col px-0.5 text-[13px]"><b class="truncate font-medium" title={r.name}>{r.name}</b><span class="truncate text-muted">{r.label}</span></span>
      </button>
    {:else}
      <p class="col-span-full text-muted">Keine passende Referenz gefunden.</p>
    {/each}
  </div>
  {#if list.length > limit}
    <div class="flex justify-center pt-6"><Button onclick={() => (limit += 60)}>Mehr anzeigen ({list.length - limit} weitere)</Button></div>
  {/if}
</Dialog>
