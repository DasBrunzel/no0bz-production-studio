export const STATUS = {
  unreviewed: { label: "ungeprüft", icon: "pending", tone: "warn" },
  approved: { label: "freigegeben", icon: "check", tone: "ok" },
  rejected: { label: "abgelehnt", icon: "x", tone: "bad" },
};

/** Stichwörter zum Ablehnungsgrund; gleiche Liste wie review.REJECT_REASONS (Unit-Test prüft das). */
export const REJECT_REASONS = ["Text", "unscharf", "Gesicht falsch", "abgeschnitten", "Hände/Anatomie", "Ort falsch", "Kleidung falsch", "Objekt falsch", "Stil", "Belichtung", "Geschmack", "Sonstiges"];

const ROLES = { character: "Charakter", outfit: "Outfit", location: "Ort", object: "Objekt", lighting: "Licht", style: "Stil" };
export const roleLabel = (r) => ROLES[r] || r;

export const CARD_FIELDS = [
  ["display_name", "Name"],
  ["group", "Gruppe (z. B. Instrumente)"],
  ["category", "Kategorie (verschiebt den Ordner)"],
  ["role", "Rolle / Funktion"],
  ["age", "Alter"],
  ["origin", "Herkunft"],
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
/** Wirksame Herkunft (nur Anzeige). Ohne Angabe gilt vorsichtshalber das Foto einer realen Person. */
export const originLabel = (o) => (o === "fictional" ? "Erfunden" : o === "real_photo" ? "Foto" : "");
export const AGE_HELP = "Das Alter bestimmt den Modus: ab 18 Erwachsenen-Modus, darunter Kinder-/Jugend-Modus (Erwachsenen-Inhalt dauerhaft gesperrt).";
/** Spiegel der Backend-Regel (content_policy.age_mode), nur zur Anzeige; es entscheidet der Server. */
export function ageMode(text) {
  const t = (text || "").trim();
  if (!t) return "unspecified";
  if (/\b(kind|kinder|jugendlich\w*|teen\w*|child\w*|minor|minderj\w*|junge|maedchen|mädchen|boy|girl)\b/i.test(t)) return "minor";
  const m = t.match(/\d+/);
  return m ? (Number(m[0]) < 18 ? "minor" : "adult") : "unspecified";
}
export const ageModeLabel = (m) => (m === "adult" ? "Erwachsen" : m === "minor" ? "Kinder-/Jugend-Modus" : "Alter nicht angegeben");
export const ORIGIN_OPTIONS = [
  ["", "Nicht angegeben (gilt als Foto einer realen Person)"],
  ["fictional", "Erfundene Figur"],
  ["real_photo", "Foto einer realen Person"],
];
export const uniq = (a) => [...new Set(a)].filter(Boolean).sort((x, y) => x.localeCompare(y, "de"));
export const baseName = (p) => (p || "").split(/[\\/]/).pop();
export const num = (v, digits = 1) => Number(v).toLocaleString("de-DE", { maximumFractionDigits: digits });
/** Groesse aus MB (wie das Backend: 1 MB = 2^20 Byte) */
export const fileSize = (mb) => (mb == null ? "Größe unbekannt" : mb >= 1024 ? `${num(mb / 1024)} GB` : `${num(mb, 0)} MB`);
/** Groesse aus Byte (1 GB = 2^30) */
export const bytesLabel = (n) => (n == null ? "Größe unbekannt" : n >= 1024 ** 3 ? `${num(n / 1024 ** 3)} GB` : `${num(n / 1024 ** 2, 0)} MB`);
export const HASH_SOURCE = { "catalog+size": "Katalog, Größe passt", computed: "berechnet" };
/** Hostname einer https-Adresse, sonst "" (dann wird auch kein Link gezeigt). */
export function host(url) {
  try {
    const u = new URL(url);
    return u.protocol === "https:" ? u.hostname : "";
  } catch {
    return "";
  }
}
export function duration(seconds) {
  const s = Math.max(0, Math.round(seconds || 0));
  if (s >= 3600) return `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")} h`;
  return s < 60 ? `${s} s` : `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")} min`;
}

/** Ablage nach Modell (flux2_klein_9b …), keine Karte einer Figur, eines Orts oder Requisits. */
export const isModelFolder = (card) => !!card.is_model_folder;
export const images = (n) => `${n} ${n === 1 ? "Bild" : "Bilder"}`;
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
