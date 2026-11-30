<script>
  // options: Texte oder [Wert, Text]
  let { label, value = $bindable(""), options } = $props();
  const list = $derived(options.map((o) => (Array.isArray(o) ? o : [o, o])));
  // Verschwindet der gewaehlte Wert (z. B. Gruppe entfernt), gilt wieder „alle“.
  $effect(() => {
    if (value && list.length && !list.some(([v]) => v === value)) value = "";
  });
</script>

<label class="field">
  <span>{label}</span>
  <select bind:value>
    <option value="">alle</option>
    {#each list as [v, text] (v)}<option value={v}>{text}</option>{/each}
  </select>
</label>
