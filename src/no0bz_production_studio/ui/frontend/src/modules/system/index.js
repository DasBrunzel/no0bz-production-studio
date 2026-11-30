import { registerPage } from "../../lib/modules.svelte.js";
import Settings from "../../pages/Settings.svelte";
import System from "../../pages/System.svelte";

registerPage("system", "einstellungen", Settings, { topOnMobile: true });
registerPage("system", "system", System);
