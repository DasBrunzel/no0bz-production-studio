// Zugriff auf die lokale API. Fehlertexte des Backends (detail) werden unveraendert gezeigt.
export async function api(url, opts) {
  let r;
  try {
    r = await fetch(url, opts);
  } catch {
    throw new Error("Studio-Server nicht erreichbar. Läuft scripts/linux/start.sh bzw. scripts/windows/start.ps1 noch?");
  }
  let data = null;
  try {
    data = await r.json();
  } catch {}
  if (r.status === 401 && !String(url).startsWith("/api/auth/")) window.dispatchEvent(new Event("studio-auth"));
  if (!r.ok) {
    const d = data && data.detail;
    const text = Array.isArray(d)
      ? d.map((x) => `${(x.loc || []).slice(1).join(".")}: ${x.msg}`).join("; ")
      : typeof d === "string" ? d : d ? JSON.stringify(d) : `Fehler ${r.status}`;
    // Schutzsperre: verstaendlich melden, ohne Wege zur Freischaltung zu nennen.
    if (text.startsWith("Erwachsenen-Inhalt zusammen mit Foto-Referenzen"))
      throw Object.assign(new Error("Erwachsenen-Inhalt mit Fotos realer Personen ist gesperrt. Ändere die Szene oder entferne diese Referenzen."), { status: r.status });
    throw Object.assign(new Error(text), { status: r.status });
  }
  return data;
}

/** 404 auf einen festen Endpunkt: Der laufende Server kennt ihn noch nicht. */
export const OUTDATED = "Der laufende Studio-Server kennt diese Funktion noch nicht. Bitte das Studio neu starten.";
export const explain = (e) => (e.status === 404 ? OUTDATED : e.message);

const send = (method) => (url, body, signal) =>
  api(url, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal });
export const post = send("POST");
export const put = send("PUT");

export const qs = (o) => new URLSearchParams(o).toString();
export const refImage = (id, full) => "/api/ref-image?" + qs({ id, thumb_: full ? 0 : 1 });
export const cardImage = (key, filename, full) => "/api/card-image?" + qs({ key, filename, thumb_: full ? 0 : 1 });
export const resultVideo = (path) => "/api/result-video?" + qs({ path });
export const resultImage = (path, full) => "/api/result-image?" + qs({ path, thumb_: full ? 0 : 1 });
