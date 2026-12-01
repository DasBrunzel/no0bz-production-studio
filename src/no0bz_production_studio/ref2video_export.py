"""Charakter-Editor: Export des Referenzpakets fuer Ref2Video (MiniMax H3).

Vorgaben (Drittseiten, 2026-12-01, offizielle MiniMax-Doku nicht gefunden): hoechstens 9 Referenzbilder je Anfrage, insgesamt 12 Dateien mit Video/Audio,
Kantenlaenge 256 bis 5760 px, Seitenverhaeltnis 0,4 bis 2,5, hoechstens 30 MB je Bild. Die Close-up- und Ausdrucks-Reihen (4:1) liegen ausserhalb des
Seitenverhaeltnisses und werden deshalb in einzelne Quadrate zerlegt. Export = neue Dateien in einem neuen Ordner in der Kartenmappe; nichts wird ueberschrieben.
"""
import re
from pathlib import Path

from PIL import Image

from .errors import StudioError

MAX_IMAGES = 9
MIN_EDGE, MAX_EDGE = 256, 5760
MIN_RATIO, MAX_RATIO = 0.4, 2.5
MAX_BYTES = 30 * 2**20
VIEWS = ["vorn", "Dreiviertel", "Profil", "hinten"]
PREFIX = "Export_Ref2Video"


def candidates(state: dict) -> list[dict]:
    """Moegliche Bilder aus dem Editor-Zustand: id, Beschriftung, Datei, ggf. Teil (0..3) einer Vierer-Reihe, Vorauswahl."""
    out = []
    if state.get("photo"):
        out.append({"id": "photo", "label": "Ausgangsfoto (Ganzkörper)", "file": state["photo"], "part": None, "default": True})
    steps = state.get("steps", {})

    def approved(step):
        s = steps.get(step) or {}
        return s.get("approved") if s.get("status") == "approved" else None

    if approved("sheet"):
        out.append({"id": "sheet", "label": "Charakterbogen (vier Ansichten)", "file": approved("sheet"), "part": None, "default": True})
    if approved("closeups"):
        for i, v in enumerate(VIEWS):
            out.append({"id": f"closeups:{i}", "label": f"Close-up {v}", "file": approved("closeups"), "part": i, "default": True})
    if approved("expressions"):
        exp = (steps["expressions"].get("params") or {}).get("expressions") or [""] * 4
        for i in range(4):
            out.append({"id": f"expressions:{i}", "label": f"Ausdruck {i + 1}" + (f": {exp[i]}" if i < len(exp) and exp[i] else ""),
                        "file": approved("expressions"), "part": i, "default": i == 1})
    base = list(out)
    for cid, u in (state.get("upscales") or {}).items():
        src = next((c for c in base if c["id"] == cid), None)
        if src and u.get("status") == "approved" and u.get("approved"):
            out.append({"id": "up:" + cid, "label": src["label"] + " (2x hochskaliert)", "file": u["approved"], "part": None, "default": False})
    return out


def upscale_sources(state: dict) -> list[dict]:
    """Bilder, die sich hochskalieren lassen (ohne den ganzen Bogen: 6144x3072 passt nicht in 8 GB), mit Zustand des Schritts."""
    ups = state.get("upscales") or {}
    out = []
    for c in candidates(state):
        if c["id"] == "sheet" or c["id"].startswith("up:"):
            continue
        u = ups.get(c["id"]) or {}
        out.append({**c, "status": u.get("status", "none"), "job": u.get("job"), "result": u.get("result"), "approved": u.get("approved"), "error": u.get("error", "")})
    return out


def slug(label: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", label.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue")).strip("_")
    return s[:40] or "bild"


def tile(img: Image.Image, part: int) -> Image.Image:
    w, h = img.size
    tw = w // 4
    return img.crop((part * tw, 0, (part + 1) * tw, h))


def check_size(img: Image.Image, label: str) -> None:
    w, h = img.size
    if not (MIN_EDGE <= w <= MAX_EDGE and MIN_EDGE <= h <= MAX_EDGE):
        raise StudioError(f"{label}: {w}x{h} liegt ausserhalb von {MIN_EDGE} bis {MAX_EDGE} px je Kante.")
    if not MIN_RATIO <= w / h <= MAX_RATIO:
        raise StudioError(f"{label}: Seitenverhaeltnis {w / h:.2f} liegt ausserhalb von {MIN_RATIO} bis {MAX_RATIO}.")


def prepare(folder: Path, state: dict, ids: list[str], max_images: int = MAX_IMAGES) -> list[tuple[int, dict, Image.Image]]:
    """Gewaehlte, freigegebene Bilder laden, Reihen in Quadrate zerlegen, Groessen pruefen."""
    folder = Path(folder)
    cand = {c["id"]: c for c in candidates(state)}
    ids = list(dict.fromkeys(ids))
    if not ids:
        raise StudioError("Bitte mindestens ein Bild waehlen.")
    if len(ids) > max_images:
        raise StudioError(f"Hoechstens {max_images} Bilder.")
    unknown = [i for i in ids if i not in cand]
    if unknown:
        raise StudioError("Unbekanntes oder noch nicht freigegebenes Bild: " + ", ".join(unknown))
    prepared = []
    for n, i in enumerate(ids, 1):
        c = cand[i]
        src = (folder / c["file"]).resolve()
        if src.parent != folder.resolve() or not src.is_file():
            raise StudioError(f"Datei fehlt: {c['file']}")
        with Image.open(src) as im:
            im = im.convert("RGB") if im.mode not in ("RGB", "RGBA") else im.copy()
        if c["part"] is not None:
            im = tile(im, c["part"])
        check_size(im, c["label"])
        prepared.append((n, c, im))
    return prepared


def export(folder: Path, state: dict, ids: list[str], title: str) -> dict:
    """Schreibt die gewaehlten Bilder (Reihenfolge wie gewaehlt) in einen neuen Ordner `Export_Ref2Video[_n]` der Kartenmappe."""
    folder = Path(folder)
    prepared = prepare(folder, state, ids)
    dest = folder / PREFIX
    k = 2
    while dest.exists():
        dest = folder / f"{PREFIX}_{k}"
        k += 1
    dest.mkdir()
    rows, warnings = [], []
    for n, c, im in prepared:
        name = f"{n:02d}_{slug(c['label'])}.png"
        im.save(dest / name, "PNG")
        size = (dest / name).stat().st_size
        if size > MAX_BYTES:
            warnings.append(f"{name}: {size / 2**20:.1f} MB (Grenze {MAX_BYTES // 2**20} MB), bitte verkleinern.")
        rows.append({"n": n, "file": name, "label": c["label"], "w": im.size[0], "h": im.size[1], "mb": round(size / 2**20, 2)})
    lines = [f"# Ref2Video-Referenzen: {title}", "", f"{len(rows)} Bilder (Grenze {MAX_IMAGES} je Anfrage). Reihenfolge = Bildnummer im Prompt (Image 1, Image 2, ...).", "",
             "| Nr. | Datei | Inhalt | Groesse | MB |", "|---|---|---|---|---|"]
    lines += [f"| {r['n']} | {r['file']} | {r['label']} | {r['w']}x{r['h']} | {r['mb']} |" for r in rows]
    lines += ["", "Vorgaben (Drittseiten, nicht offiziell bestaetigt): bis 9 Bilder, insgesamt 12 Dateien mit Video/Audio; Kante 256 bis 5760 px; Seitenverhaeltnis 0,4 bis 2,5.",
              "Tipp: saubere, gut ausgeleuchtete Referenzen, nicht mehr Bilder als noetig; die Bilder bleiben im Original in der Kartenmappe unveraendert."]
    (dest / "liste.md").write_text("\n".join(lines) + "\n", "utf-8")
    return {"folder": dest.name, "files": rows, "warnings": warnings}


VIDEO_SIZES = {"klein": (640, 352), "mittel": (1152, 640)}
VIDEO_FRAMES = {22: "ca. 1 Sekunde", 39: "ca. 1,6 Sekunden", 56: "ca. 2,3 Sekunden"}
VIDEO_MIN_REFS, VIDEO_MAX_REFS = 2, 5
DEFAULT_ACTION = "walks slowly toward the camera and smiles a little"


def video_prompt(n_refs: int, action: str, youth_style: str | None = None) -> str:
    """Prompt im H3-Format; `action` ist geprueft (eine Zeile, ohne Klammern). `youth_style`: None = Erwachsene, sonst 'illustration' oder 'photo' (Kinder-/Jugend-Karte)."""
    pics = " and ".join(f"<Picture {i}>" for i in range(1, n_refs + 1)) if n_refs <= 2 else f"<Picture 1> to <Picture {n_refs}>"
    if youth_style == "illustration":
        return (f"Soft watercolor picture-book animation in exactly the style of {pics}. The child shown in {pics} stands on a plain off-white floor and {action}. "
                "Their face, hair, skin, clothing and accessories stay exactly as in the reference pictures, fully dressed in everyday clothes. Static camera, soft even light.")
    if youth_style == "photo":
        return (f"Live-action video. The child shown in {pics} stands on a plain light grey studio floor and {action}. "
                "Their face, hair, skin, clothing and accessories stay exactly as in the reference pictures, fully dressed in everyday clothes. Static camera, soft even light.")
    return (f"Live-action video. The person shown in {pics} stands on a plain light grey studio floor and {action}. "
            "Their face, hair, skin, body, clothing and accessories stay exactly as in the reference pictures. Static camera, soft even light.")
