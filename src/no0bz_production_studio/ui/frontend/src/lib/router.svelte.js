// Adressen: #/<seite>?ergebnis=<pfad> | ?karte=<key>&bild=<datei> | ?ansicht=<ref-id> | ?vergleich=<pfad>&mit=<pfad>
// Einstellungen: ?abschnitt=<name>
import { mayLeave, unsaved } from "./ui.svelte.js";

export const PAGES = [
  { id: "erzeugen", label: "Erzeugen", icon: "create" },
  { id: "warteschlange", label: "Warteschlange", icon: "queue" },
  { id: "galerie", label: "Galerie", icon: "gallery" },
  { id: "kartei", label: "Kartei", icon: "card" },
  { id: "referenzen", label: "Referenzen", icon: "layers" },
  { id: "einstellungen", label: "Einstellungen", icon: "gear" },
  { id: "system", label: "System", icon: "terminal" },
];

function parse() {
  const raw = location.hash.replace(/^#\/?/, "");
  const cut = raw.indexOf("?");
  const page = cut < 0 ? raw : raw.slice(0, cut);
  return {
    page: PAGES.some((p) => p.id === page) ? page : PAGES[0].id,
    params: cut < 0 ? {} : Object.fromEntries(new URLSearchParams(raw.slice(cut + 1))),
  };
}

export const route = $state(parse());
let last = location.hash;
let openedHere = false; // Overlay wurde auf dieser Seite geoeffnet: Schliessen = Zurueck

function apply() {
  last = location.hash;
  Object.assign(route, parse());
  if (!Object.keys(route.params).length) openedHere = false;
}

const build = (page, params = {}) => {
  const q = new URLSearchParams(params).toString();
  return `#/${page}${q ? "?" + q : ""}`;
};

/** Overlay ueber der aktuellen Seite oeffnen (neuer Verlaufseintrag). */
export function openOverlay(params) {
  openedHere = !Object.keys(route.params).length;
  location.hash = build(route.page, params);
}

/** Inhalt des Overlays wechseln, ohne den Verlauf zu verlaengern. Prueft auf Ungespeichertes. */
export async function swapOverlay(params, keys) {
  if (!(await mayLeave(keys))) return false;
  history.replaceState(null, "", build(route.page, params));
  apply();
  return true;
}

export async function closeOverlay() {
  if (!(await mayLeave())) return;
  if (openedHere) history.back();
  else {
    history.replaceState(null, "", build(route.page));
    apply();
  }
}

addEventListener("hashchange", async () => {
  const target = location.hash;
  if (target === last) return;
  if (Object.values(unsaved).some(Boolean)) {
    history.replaceState(null, "", last || build(route.page));
    if (!(await mayLeave())) return;
    location.hash = target;
    return;
  }
  apply();
});
