<script>
  // options: Texte oder [Wert, Text]
  import Field from "./Field.svelte";
  import Select from "./Select.svelte";
  let { label, value = $bindable(""), options, class: extra = "" } = $props();
  const list = $derived(options.map((o) => (Array.isArray(o) ? o : [o, o])));
  // Verschwindet der gewaehlte Wert (z. B. Gruppe entfernt), gilt wieder „alle“.
  $effect(() => {
    if (value && list.length && !list.some(([v]) => v === value)) value = "";
  });
</script>

<Field {label} class={extra}>
  <Select bind:value>
    <option value="">alle</option>
    {#each list as [v, text] (v)}<option value={v}>{text}</option>{/each}
  </Select>
</Field>
