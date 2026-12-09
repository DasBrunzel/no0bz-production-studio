// Meldet die schon neu gebauten Seiten an. Alle anderen zeigen einen Hinweis mit Link zur bisherigen Oberflaeche.
import { registerPage } from "@lib/modules.svelte.js";
import Home from "../pages/Home.svelte";
import Generate from "../pages/Generate.svelte";
import Gallery from "../pages/Gallery.svelte";
import Queue from "../pages/Queue.svelte";
import Kartei from "../pages/Kartei.svelte";
import References from "../pages/References.svelte";
import CharacterHub from "../pages/CharacterHub.svelte";
import Settings from "../pages/Settings.svelte";
import System from "../pages/System.svelte";
import VideoMaker from "../pages/VideoMaker.svelte";
import PropMaker from "../pages/PropMaker.svelte";
import LocationMaker from "../pages/LocationMaker.svelte";
import T2IMaker from "../pages/T2IMaker.svelte";

registerPage("home", "start", Home);
registerPage("reference", "erzeugen", Generate);
registerPage("reference", "galerie", Gallery);
registerPage("reference", "warteschlange", Queue);
registerPage("reference", "kartei", Kartei);
registerPage("reference", "referenzen", References);
registerPage("character", "charakter", CharacterHub);
registerPage("props", "requisit-erzeugen", PropMaker);
registerPage("locations", "ort-erzeugen", LocationMaker);
registerPage("t2i", "text-zu-bild", T2IMaker);
registerPage("video", "video-erzeugen", VideoMaker);
registerPage("system", "einstellungen", Settings);
registerPage("system", "system", System);
