// Erkennt, ob der Server inzwischen eine neuere Oberflaeche ausliefert (Dateinamen enthalten einen Hash).
export const version = $state({ outdated: false });

const mine = import.meta.url.split("/").pop().split("?")[0];

export async function checkVersion() {
  if (import.meta.env.DEV || document.hidden || version.outdated) return;
  try {
    const r = await fetch("./", { cache: "no-store" });
    if (!r.ok) return;
    const html = await r.text();
    // Nur melden, wenn die Antwort wirklich diese Oberflaeche ist.
    if (/assets\/index-[\w-]+\.js/.test(html) && !html.includes(mine)) version.outdated = true;
  } catch {}
}
