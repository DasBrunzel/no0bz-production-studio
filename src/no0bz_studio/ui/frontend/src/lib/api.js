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
  if (!r.ok) {
    const d = data && data.detail;
    if (Array.isArray(d)) throw new Error(d.map((x) => `${(x.loc || []).slice(1).join(".")}: ${x.msg}`).join("; "));
    throw new Error(typeof d === "string" ? d : d ? JSON.stringify(d) : `Fehler ${r.status}`);
  }
  return data;
}

const send = (method) => (url, body) =>
  api(url, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
export const post = send("POST");
export const put = send("PUT");

export const qs = (o) => new URLSearchParams(o).toString();
export const refImage = (id, full) => "/api/ref-image?" + qs({ id, thumb_: full ? 0 : 1 });
export const cardImage = (key, filename, full) => "/api/card-image?" + qs({ key, filename, thumb_: full ? 0 : 1 });
export const resultImage = (path, full) => "/api/result-image?" + qs({ path, thumb_: full ? 0 : 1 });
