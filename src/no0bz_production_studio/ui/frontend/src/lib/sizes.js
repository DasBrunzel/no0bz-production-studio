// Bildgroessen: Auswahl, Rundung und Pruefung (massgeblich bleibt das Backend).
import { num } from "./labels.js";

export const megapixels = (w, h) => (w * h) / 1e6;

/** Gleiche Groessen-ID, falls erlaubt, sonst die Groesse, die 1280 × 720 am naechsten kommt. */
export function pickSize(all, id, expert) {
  const sizes = all.filter((s) => expert || !s.expert_only);
  if (!sizes.length || sizes.some((s) => s.id === id)) return id;
  const gap = (s) => Math.abs(megapixels(s.w, s.h) - 0.92);
  return sizes.reduce((a, b) => (gap(b) < gap(a) ? b : a)).id;
}

/** Auf erlaubte Schrittweite und Grenzen runden. */
export function snap(value, { min, max, step }) {
  const v = Math.round((Number(value) || min) / step) * step;
  return Math.min(Math.floor(max / step) * step, Math.max(Math.ceil(min / step) * step, v));
}

/** null oder { tone, text }; tone "bad" = wird abgelehnt. */
export function checkSize(w, h, limits, expert) {
  if (!limits) return null;
  const valid = (v) => Number.isInteger(v) && v >= limits.min && v <= limits.max && v % limits.step === 0;
  if (!valid(w) || !valid(h))
    return { tone: "bad", text: `Breite und Höhe: ${limits.min} bis ${limits.max} px in Schritten von ${limits.step}.` };
  const mp = megapixels(w, h);
  const cap = expert ? limits.max_mp_expert : limits.max_mp;
  if (mp > cap) {
    const hint = !expert && mp <= limits.max_mp_expert ? " Im Experten-Modus ist mehr möglich." : "";
    return { tone: "bad", text: `${num(mp, 2)} Megapixel sind zu viel, erlaubt sind ${num(cap)}.${hint}` };
  }
  if (mp > limits.max_mp) return { tone: "warn", text: `${num(mp, 2)} Megapixel: Das kann lange dauern oder den VRAM überlasten.` };
  return null;
}
