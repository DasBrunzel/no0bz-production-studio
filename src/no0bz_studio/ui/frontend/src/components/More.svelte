<script>
  let { total, limit = $bindable(), step = 120 } = $props();
</script>

{#if total > limit}
  <div class="more">
    <button type="button" class="btn" onclick={() => (limit += step)}>Weitere anzeigen ({total - limit} übrig)</button>
  </div>
{/if}
