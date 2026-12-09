<script>
  import { control } from "./styles.js";
  let { value = $bindable(), class: extra = "", ...rest } = $props();
</script>

<textarea bind:value class="{control} block resize-y leading-relaxed {extra}" {...rest}></textarea>
