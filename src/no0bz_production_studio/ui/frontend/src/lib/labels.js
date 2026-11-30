export const STATUS = {
  unreviewed: { label: "ungeprüft", icon: "pending", tone: "warn" },
  approved: { label: "freigegeben", icon: "check", tone: "ok" },
  rejected: { label: "abgelehnt", icon: "x", tone: "bad" },
};

const ROLES = { character: "Charakter", outfit: "Outfit", location: "Ort", object: "Objekt", lighting: "Licht", style: "Stil" };
export const roleLabel = (r) => ROLES[r] || r;

export const CARD_FIELDS = [
  ["display_name", "Name"],
  ["group", "Gruppe (z. B. Instrumente)"],
  ["category", "Kategorie (verschiebt den Ordner)"],
  ["role", "Rolle / Funktion"],
  ["age", "Alter"],
  ["description", "Beschreibung"],
  ["appearance", "Aussehen"],
  ["outfit", "Outfit"],
  ["traits", "Besonderheiten"],
  ["tags", "Tags (Komma)"],
  ["notes", "Notizen"],
];
export const CARD_LONG = ["description", "appearance", "outfit", "traits", "notes"];

export const INFO_FIELDS = [
  ["title", "Anzeigename"],
  ["group", "Gruppe (nur dieses Bild)"],
  ["model", "Modell"],
  ["lora", "LoRA(s)"],
  ["duration_s", "Dauer (s)"],
  ["seed", "Seed"],
  ["source", "Quelle"],
  ["created", "Erstellt"],
  ["prompt", "Prompt"],
  ["notes", "Notizen zum Bild"],
];
export const INFO_LONG = ["prompt", "notes"];

/** Schwellen wie in docs/QC_FACE.md. */
export function similarity(v) {
  if (v == null) return { label: "kein Gesicht", icon: "minus", tone: "" };
  const n = v.toLocaleString("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  if (v >= 0.5) return { label: n + " passt", icon: "check", tone: "ok" };
  if (v >= 0.35) return { label: n + " unsicher", icon: "alert", tone: "warn" };
  return { label: n + " weicht ab", icon: "x", tone: "bad" };
}

export const usable = (w) => w.available !== false; // aeltere Server liefern das Feld nicht
export const uniq = (a) => [...new Set(a)].filter(Boolean).sort((x, y) => x.localeCompare(y, "de"));
export const baseName = (p) => (p || "").split(/[\\/]/).pop();
export const num = (v, digits = 1) => Number(v).toLocaleString("de-DE", { maximumFractionDigits: digits });
export function duration(seconds) {
  const s = Math.max(0, Math.round(seconds || 0));
  return s < 60 ? `${s} s` : `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")} min`;
}

// Wie MODEL_FOLDERS im Backend: Ablage nach Modell, keine Karte einer Figur, eines Orts oder Requisits.
const MODEL_FOLDERS = new Set(["qwen_image_edit_2511", "flux2_klein_4b", "flux2_klein_9b", "minimax_h3_image"]);
export const isModelFolder = (name) => MODEL_FOLDERS.has(name);
export const CATEGORIES = ["Charakter", "Ort", "Requisit"];
const PLURAL = { Charakter: "Charaktere", Ort: "Orte", Requisit: "Requisiten" };
export const plural = (c) => PLURAL[c] || c;

const PHASES = {
  queued: "Wartet in ComfyUI",
  loading: "Modelle werden geladen",
  sampling: "Bild entsteht",
  decoding: "Bild wird dekodiert",
  saving: "Bild wird gespeichert",
};
export const phaseLabel = (p) => PHASES[p] || "Wird vorbereitet";
