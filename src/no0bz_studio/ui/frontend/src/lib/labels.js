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

export const uniq = (a) => [...new Set(a)].filter(Boolean).sort((x, y) => x.localeCompare(y, "de"));
export const baseName = (p) => (p || "").split(/[\\/]/).pop();
/** Wie REF12 im Backend; dient nur als Hinweis, geprueft wird dort. */
export const isRef12 = (file) => /(^|[^a-z0-9])ref[ _-]?[12]([^0-9]|$)/i.test(file);
export const kadeOk = (ref) => !!ref && ref.kade && !isRef12(baseName(ref.id));
