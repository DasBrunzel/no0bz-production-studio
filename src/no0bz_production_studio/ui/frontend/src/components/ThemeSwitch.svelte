<script>
  import Segmented from "./Segmented.svelte";
  import { ui, setTheme } from "../lib/ui.svelte.js";
</script>

<Segmented label="Darstellung" hideLabel value={ui.theme} onchange={setTheme}
  options={[["dark", "Dunkel", "moon"], ["light", "Hell", "sun"], ["system", "System", "screen"]]} />
