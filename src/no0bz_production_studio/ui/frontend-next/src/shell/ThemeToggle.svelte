<script>
  import { ui, setTheme } from "@lib/ui.svelte.js";
  import Icon from "@old/components/Icon.svelte";
  const modes = [["dark", "Dunkel", "moon"], ["light", "Hell", "sun"], ["system", "System", "screen"]];
</script>

<div class="flex rounded-xl border border-line bg-bg/60 p-0.5" role="radiogroup" aria-label="Darstellung">
  {#each modes as [id, label, icon] (id)}
    <button
      type="button"
      role="radio"
      aria-checked={ui.theme === id}
      aria-label={label}
      title={label}
      class="grid h-8 flex-1 place-items-center rounded-[10px] transition-colors duration-150 {ui.theme === id ? 'bg-raised text-fg shadow-sm' : 'text-muted hover:text-fg'}"
      onclick={() => setTheme(id)}
    ><Icon name={icon} size={16} /></button>
  {/each}
</div>
