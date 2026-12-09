<script>
  // Zustand immer als Symbol plus Text, nie nur als Farbe.
  import Icon from "@old/components/Icon.svelte";
  let { icon, tone = "", label } = $props();
  const color = { ok: "text-ok", warn: "text-warn", bad: "text-bad", "": "text-muted" };
</script>

<span class="inline-flex items-center gap-1.5 text-[13px] whitespace-nowrap {color[tone]}"><Icon name={icon} size={14} />{label}</span>
