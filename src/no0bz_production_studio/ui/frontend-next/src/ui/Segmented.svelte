<script>
  // options: [Wert, Text, Symbol?]
  import Icon from "@old/components/Icon.svelte";
  let { label, value, options, onchange, hideLabel = false, iconsOnly = false } = $props();
  const name = $props.id();
</script>

<fieldset class="m-0 min-w-0 border-0 p-0" aria-label={hideLabel ? label : undefined}>
  {#if !hideLabel}<legend class="mb-1.5 p-0 text-[13px] text-muted">{label}</legend>{/if}
  <div class="flex rounded-xl border border-line-strong bg-bg p-0.5">
    {#each options as [v, text, icon] (v)}
      <label class="relative flex-1 cursor-pointer" title={iconsOnly ? text : undefined}>
        <input type="radio" {name} value={v} checked={v === value} aria-label={iconsOnly ? text : undefined} class="peer absolute inset-0 size-full cursor-pointer opacity-0" onchange={() => onchange(v)} />
        <span class="flex h-9 items-center justify-center gap-2 rounded-[10px] px-3 text-muted transition-colors duration-150 peer-checked:bg-raised peer-checked:font-semibold peer-checked:text-fg peer-checked:shadow-sm peer-focus-visible:outline-2 peer-focus-visible:outline-accent hover:text-fg">
          {#if icon}<Icon name={icon} size={16} />{/if}{#if !iconsOnly}{text}{/if}
        </span>
      </label>
    {/each}
  </div>
</fieldset>
