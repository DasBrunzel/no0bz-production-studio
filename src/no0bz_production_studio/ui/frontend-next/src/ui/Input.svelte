<script>
  import { control } from "./styles.js";
  let { value = $bindable(), type = "text", class: extra = "", ...rest } = $props();
</script>

{#if type === "number"}
  <input type="number" bind:value class="{control} {extra}" {...rest} />
{:else if type === "search"}
  <input type="search" bind:value class="{control} {extra}" {...rest} />
{:else}
  <input bind:value class="{control} {extra}" {...rest} />
{/if}
