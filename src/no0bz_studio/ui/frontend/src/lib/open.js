import { openOverlay } from "./router.svelte.js";

/** Referenz oeffnen: Karte des Ordners, sonst nur das Bild (Pfad: <Index>/<Ordner>/<Datei>). */
export function openRef(r) {
  const parts = r.id.split("/");
  if (parts.length === 3) openOverlay({ karte: `${parts[0]}/${parts[1]}`, bild: parts[2] });
  else openOverlay({ ansicht: r.id });
}
