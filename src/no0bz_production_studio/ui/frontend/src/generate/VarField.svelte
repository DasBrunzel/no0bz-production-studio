<script>
  // Eine Workflow-Variable: Auswahlliste oder Zahlenfeld, wenn das Manifest `var_ui` sie beschreibt, sonst freier Text.
  import Field from "../ui/Field.svelte";
  import Select from "../ui/Select.svelte";
  import Input from "../ui/Input.svelte";

  let { name, ui = null, fallback = "", vars } = $props();
  const label = $derived(ui?.label ?? (fallback !== "" ? `${name} (Standard ${fallback})` : name));
</script>

{#if ui?.choices}
  <Field {label} hint={ui.hint ?? ""}>
    <Select bind:value={vars[name]}>
      {#each ui.choices as c (c.value)}<option value={c.value}>{c.label}</option>{/each}
    </Select>
  </Field>
{:else if ui?.type === "number"}
  <Field label="{label}{fallback !== '' ? ` (Standard ${fallback})` : ''}" hint={ui.hint ?? ""}>
    <Input type="number" class="font-mono" min={ui.min} max={ui.max} step={ui.step ?? "any"} bind:value={vars[name]} />
  </Field>
{:else}
  <Field {label}><Input class="font-mono" bind:value={vars[name]} /></Field>
{/if}
