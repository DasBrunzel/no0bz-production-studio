<script>
  // options: [Wert, Text, Symbol?]
  import Icon from "./Icon.svelte";
  let { label, value, options, onchange, hideLabel = false, iconsOnly = false } = $props();
  const name = $props.id();
</script>

<fieldset class="field" aria-label={hideLabel ? label : undefined}>
  {#if !hideLabel}<legend>{label}</legend>{/if}
  <div class="seg">
    {#each options as [v, text, icon] (v)}
      <label title={iconsOnly ? text : undefined}>
        <input type="radio" {name} value={v} checked={v === value} aria-label={iconsOnly ? text : undefined} onchange={() => onchange(v)} />
        <span>{#if icon}<Icon name={icon} size={16} />{/if}{#if !iconsOnly}{text}{/if}</span>
      </label>
    {/each}
  </div>
</fieldset>

<style>
  legend { float: left; margin-bottom: 5px; padding: 0; }
  .seg { clear: both; width: 100%; }
</style>
