import { registerPage } from "../../lib/modules.svelte.js";
import Generate from "../../pages/Generate.svelte";
import Queue from "../../pages/Queue.svelte";
import Gallery from "../../pages/Gallery.svelte";
import Kartei from "../../pages/Kartei.svelte";
import References from "../../pages/References.svelte";
import QueueBadge from "./QueueBadge.svelte";

registerPage("reference", "erzeugen", Generate);
registerPage("reference", "warteschlange", Queue, { badge: QueueBadge });
registerPage("reference", "galerie", Gallery);
registerPage("reference", "kartei", Kartei);
registerPage("reference", "referenzen", References);
