<script>
  // Hinweis mit Symbol. Zustand immer als Symbol plus Text, nie nur als Farbe.
  import Icon from "@old/components/Icon.svelte";
  let { tone = "", icon = tone === "bad" || tone === "warn" ? "alert" : "info", children } = $props();
  const color = { bad: "text-bad", warn: "text-warn", ok: "text-ok", "": "text-muted" };
</script>

<p class="flex items-start gap-2.5 text-[13px] leading-snug [overflow-wrap:anywhere] {tone ? color[tone] : 'text-fg'}">
  <span class="mt-px flex-none {color[tone]}"><Icon name={icon} size={16} /></span>
  <span class="min-w-0">{@render children()}</span>
</p>
