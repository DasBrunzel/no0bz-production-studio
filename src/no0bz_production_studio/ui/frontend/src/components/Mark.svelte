<script>
  // Zustand immer als Symbol plus Text, nie nur als Farbe.
  import Icon from "./Icon.svelte";
  let { icon, tone = "", label } = $props();
</script>

<span class="mark {tone && 't-' + tone}"><Icon name={icon} size={14} />{label}</span>
