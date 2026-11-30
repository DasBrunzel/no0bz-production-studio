<script>
  import Icon from "./Icon.svelte";
  let { tone = "", icon = tone === "bad" || tone === "warn" ? "alert" : "info", children } = $props();
</script>

<p class="note {tone && 't-' + tone}"><Icon name={icon} size={16} /><span>{@render children()}</span></p>
