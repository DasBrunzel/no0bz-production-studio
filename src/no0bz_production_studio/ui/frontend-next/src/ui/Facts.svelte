<script>
  // Beschriftung/Wert-Paare: <dt> und <dd> als Inhalt.
  let { class: extra = "", children } = $props();
</script>

<dl class="m-0 grid grid-cols-[minmax(96px,34%)_minmax(0,1fr)] gap-x-3 gap-y-1.5 text-[13.5px] [&_dd]:m-0 [&_dd]:[overflow-wrap:anywhere] [&_dd]:whitespace-pre-wrap [&_dt]:text-muted {extra}">{@render children()}</dl>
