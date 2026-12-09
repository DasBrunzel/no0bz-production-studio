<script>
  // tone: neutral | accent | ok | warn | bad
  let { tone = "neutral", class: extra = "", children } = $props();
  const tones = {
    neutral: "border-line bg-raised text-muted",
    accent: "border-transparent bg-accent-soft text-accent",
    ok: "border-transparent bg-ok/15 text-ok",
    warn: "border-transparent bg-warn/15 text-warn",
    bad: "border-transparent bg-bad/15 text-bad",
  };
</script>

<span class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium {tones[tone]} {extra}">{@render children?.()}</span>
