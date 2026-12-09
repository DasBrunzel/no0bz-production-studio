// Meldet die schon neu gebauten Seiten an. Alle anderen zeigen einen Hinweis mit Link zur bisherigen Oberflaeche.
import { registerPage } from "@lib/modules.svelte.js";
import Home from "../pages/Home.svelte";
import Generate from "../pages/Generate.svelte";
import Gallery from "../pages/Gallery.svelte";
import Queue from "../pages/Queue.svelte";
import Kartei from "../pages/Kartei.svelte";
import References from "../pages/References.svelte";

registerPage("home", "start", Home);
registerPage("reference", "erzeugen", Generate);
registerPage("reference", "galerie", Gallery);
registerPage("reference", "warteschlange", Queue);
registerPage("reference", "kartei", Kartei);
registerPage("reference", "referenzen", References);
