// Konsolenausgabe von ComfyUI. Liegt ausserhalb der Seite, damit „Leeren“ und Pause den Seitenwechsel ueberstehen.
import { api } from "./api.js";

const MAX_LINES = 2000;

class ConsoleLog {
  lines = $state.raw([]);
  /** Waehrend der Pause gesammelte Zeilen (der Server haelt nur einen Ringpuffer). */
  held = $state.raw([]);
  paused = $state(false);
  since = 0;
  nextKey = 0;
  busy = false;

  async poll() {
    if (this.busy) return;
    this.busy = true;
    try {
      let r = await api("/api/comfy/log?since=" + this.since);
      // Server neu gestartet: Die Zaehlung beginnt von vorn.
      if (r.next < this.since) r = await api("/api/comfy/log?since=0");
      this.since = r.next;
      if (r.lines.length) {
        const fresh = r.lines.map((l) => ({ key: this.nextKey++, ...parseLine(l.text) }));
        const target = this.paused ? "held" : "lines";
        this[target] = [...this[target], ...fresh].slice(-MAX_LINES);
      }
    } finally {
      this.busy = false;
    }
  }
  toggle() {
    this.paused = !this.paused;
    if (!this.paused) {
      this.lines = [...this.lines, ...this.held].slice(-MAX_LINES);
      this.held = [];
    }
  }
  /** Leert nur die Anzeige. */
  clear() {
    this.lines = [];
    this.held = [];
  }
}
export const consoleLog = new ConsoleLog();

/** ANSI-Farben in Textstuecke zerlegen, alle anderen Steuerzeichen entfernen. */
export function parseLine(raw) {
  // Fortschrittsbalken ueberschreiben sich mit \r: nur der letzte Stand zaehlt.
  const text = (String(raw).split("\r").filter((t) => t.trim()).pop() ?? "").replace(/\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)/g, "");
  const parts = [];
  let color = "";
  let bold = false;
  let at = 0;
  const push = (t) => {
    const clean = t.replace(/[\x00-\x08\x0b-\x1f\x7f]/g, "");
    if (clean) parts.push({ text: clean, color, bold });
  };
  for (const m of text.matchAll(/\x1b\[([0-9;:?]*)[ -/]*([@-~])/g)) {
    push(text.slice(at, m.index));
    at = m.index + m[0].length;
    if (m[2] !== "m") continue;
    const codes = m[1].split(/[;:]/).map(Number);
    for (let i = 0; i < codes.length; i++) {
      const c = codes[i];
      if (c === 0) (color = ""), (bold = false);
      else if (c === 1) bold = true;
      else if (c === 22) bold = false;
      else if (c === 39) color = "";
      else if (c === 38 || c === 48) i += codes[i + 1] === 5 ? 2 : 4; // 256 Farben / RGB: ueberspringen
      else if (c >= 30 && c <= 37) color = "c" + (c - 30);
      else if (c >= 90 && c <= 97) color = "c" + (c - 90);
    }
  }
  push(text.slice(at));
  const plain = parts.map((p) => p.text).join("");
  const level = /\b(error|exception|traceback|critical)\b|\w+Error:/i.test(plain) ? "error" : /\bwarn(ing)?\b|\w+Warning:/i.test(plain) ? "warning" : "";
  return { parts, level };
}
