// Merkt sich je Projekt die Karte, fuer die Bilder erzeugt werden (nur Komfort, nur in diesem Browser).
import { isModelFolder } from "./labels.js";

const STORAGE = "studio-card-targets";
const norm = (s) => String(s || "").normalize("NFC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "-").replace(/^-|-$/g, "");

function read() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE)) || {};
  } catch {
    return {};
  }
}

export function remember(project, key) {
  try {
    const kept = Object.entries({ ...read(), [norm(project)]: key }).slice(-100);
    localStorage.setItem(STORAGE, JSON.stringify(Object.fromEntries(kept)));
  } catch {}
}

/** Karte zum Projekt: die gemerkte, wenn ihr Name noch passt, sonst eine eindeutig gleichnamige. */
export function cardFor(project, cards) {
  const name = norm(project);
  if (!name) return null;
  const same = cards.filter((c) => !isModelFolder(c) && (norm(c.folder) === name || norm(c.title) === name));
  const saved = read()[name];
  return same.find((c) => c.key === saved) || (same.length === 1 ? same[0] : null);
}
