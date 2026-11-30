import { ui } from "./ui.svelte.js";

/**
 * Tasten der Bildansichten: Pfeile, Leertaste, „?“.
 * Freigeben und Ablehnen haben bewusst keine Tasten.
 */
export function viewerKeys(e, { zoomed, prev, next, toggleZoom }) {
  if (e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key === "?") {
    e.preventDefault();
    ui.help = true;
  } else if (e.key === " ") {
    // Auf Knoepfen, Links und Klapptexten behaelt die Leertaste ihre normale Wirkung.
    if (e.repeat || e.target.closest?.("button, a, summary, [role=button]")) return;
    e.preventDefault();
    toggleZoom();
  } else if (!zoomed && e.key === "ArrowLeft") prev();
  else if (!zoomed && e.key === "ArrowRight") next();
}
