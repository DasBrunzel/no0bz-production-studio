// Seiten-Registrierung. Welche Module es gibt, sagt das Backend (/api/modules),
// welche Komponente zu einer Seite gehoert, meldet src/modules/<id>/index.js an.
import { api } from "./api.js";

const registry = new Map();

/**
 * Seite eines Moduls anmelden.
 * options.badge: kleine Komponente am Menuesymbol
 * options.topOnMobile: auf schmalen Bildschirmen oben rechts statt in der unteren Leiste
 */
export function registerPage(moduleId, pageId, component, options = {}) {
  registry.set(`${moduleId}/${pageId}`, { component, ...options });
}

// Icon-Namen des Backends → Symbole der Oberflaeche
const ICONS = { generate: "create", queue: "queue", gallery: "gallery", cards: "card", references: "layers", settings: "gear", system: "terminal", home: "home", prop: "prop", location: "location", character: "character", video: "play" };

// Nur fuer Server, die /api/modules noch nicht kennen.
const FALLBACK = [
  { id: "reference", title: "Reference Studio", status: "active", pages: [
    { id: "erzeugen", title: "Erzeugen", icon: "generate" }, { id: "warteschlange", title: "Warteschlange", icon: "queue" },
    { id: "galerie", title: "Galerie", icon: "gallery" }, { id: "kartei", title: "Kartei", icon: "cards" },
    { id: "referenzen", title: "Referenzen", icon: "references" } ] },
  { id: "system", title: "System", status: "active", pages: [
    { id: "einstellungen", title: "Einstellungen", icon: "settings" }, { id: "system", title: "System", icon: "system" } ] },
];

let current = $state.raw([]);
export const moduleList = () => current;

export async function loadModules() {
  let list;
  try {
    list = await api("/api/modules");
  } catch (e) {
    if (e.status !== 404) throw e;
    list = FALLBACK;
  }
  const seen = new Set();
  current = list
    // Das Systemmodul bleibt immer erreichbar, sonst kaeme man nicht mehr an die Einstellungen.
    .filter((m) => (m.enabled !== false || m.id === "system") && !m.nav_hidden)
    .map((m) => ({
      ...m,
      pages: m.status !== "active" ? [] : (m.pages || [])
        .filter((p) => !seen.has(p.id) && seen.add(p.id)) // doppelte Adressen: die erste gilt
        .map((p) => ({ ...p, icon: ICONS[p.icon] || "module", moduleId: m.id, ...registry.get(`${m.id}/${p.id}`) })),
    }));
}

/** Seite zur Adresse; unbekannte oder abgeschaltete Seiten fuehren zur ersten vorhandenen. */
export function findPage(id) {
  const pages = current.flatMap((m) => m.pages);
  return pages.find((p) => p.id === id) || pages[0];
}
