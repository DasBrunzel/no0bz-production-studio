"""Ausgabeformate und Aufloesungen (Kantenlaengen durch 16 teilbar, wie von den Modellen verlangt)."""
import math

from .errors import WorkflowError

# Bewusst gesetzte Groessen (aus den Tests); alle anderen Kombinationen werden berechnet.
FORMATS = {
    "16:9": {"standard": (1280, 720), "hd": (1536, 864)},
    "9:16": {"standard": (720, 1280), "hd": (864, 1536)},
    "1:1": {"standard": (1024, 1024), "hd": (1280, 1280)},    # CD, Icons, quadratische Requisiten
    "4:3": {"standard": (1024, 768), "hd": (1280, 960)},      # Requisiten
    "3:4": {"standard": (768, 1024), "hd": (960, 1280)},      # Portraet-/Lipsync-Referenzen
}

RATIOS = {"16:9": "Querformat 16:9", "9:16": "Hochformat 9:16", "1:1": "Quadrat 1:1", "4:3": "Querformat 4:3",
          "3:4": "Hochformat 3:4", "3:2": "Querformat 3:2", "2:3": "Hochformat 2:3", "21:9": "Breitbild 21:9",
          "9:21": "Hochformat 9:21"}

# Stufe -> (Anzeigename, Megapixel); fuer nicht fest hinterlegte Kombinationen
TIERS = {"sd": ("SD", 0.41), "standard": ("Standard", 0.95), "hd": ("HD", 1.4), "fhd": ("Full HD", 2.07),
         "qhd": ("QHD", 3.7), "uhd": ("UHD 4K", 8.3)}

MIN_EDGE, MAX_EDGE, STEP = 256, 4096, 16
MAX_MP, MAX_MP_EXPERT = 2.4, 8.4


def _r16(v: float) -> int:
    return max(STEP, int(round(v / STEP)) * STEP)


def size_for(ratio: str, tier: str) -> tuple[int, int]:
    if ratio not in RATIOS:
        raise WorkflowError(f"Unbekanntes Format '{ratio}'. Erlaubt: {', '.join(RATIOS)}")
    if tier not in TIERS:
        raise WorkflowError(f"Unbekannte Qualitaetsstufe '{tier}'. Erlaubt: {', '.join(TIERS)}")
    if ratio in FORMATS and tier in FORMATS[ratio]:
        return FORMATS[ratio][tier]
    a, b = (int(x) for x in ratio.split(":"))
    w = math.sqrt(TIERS[tier][1] * 1e6 * a / b)
    return _r16(w), _r16(w * b / a)


def resolve_size(fmt: str, quality: str = "standard", width: int | None = None, height: int | None = None,
                 expert: bool = False) -> tuple[int, int]:
    """Groesse aus Seitenverhaeltnis + Stufe oder frei (width/height). Prueft Grenzen."""
    if width is not None or height is not None:
        if width is None or height is None:
            raise WorkflowError("Breite und Hoehe muessen zusammen angegeben werden.")
        w, h = int(width), int(height)
        if w % STEP or h % STEP:
            raise WorkflowError(f"Breite und Hoehe muessen durch {STEP} teilbar sein.")
        if not (MIN_EDGE <= w <= MAX_EDGE and MIN_EDGE <= h <= MAX_EDGE):
            raise WorkflowError(f"Kantenlaenge nur zwischen {MIN_EDGE} und {MAX_EDGE} Pixel.")
    else:
        w, h = size_for(fmt, quality)
    limit = MAX_MP_EXPERT if expert else MAX_MP
    if w * h / 1e6 > limit and not (width is None and height is None and (fmt, quality) in _legacy()):
        raise WorkflowError(f"{w}x{h} sind {w * h / 1e6:.1f} Megapixel; erlaubt sind {limit:g} MP"
                            + ("" if expert else " (Experten-Modus erlaubt mehr)."))
    return w, h


def cap_edge(w: int, h: int, max_edge: int | None) -> tuple[int, int]:
    """Verkleinert (w, h) mit gleichem Seitenverhaeltnis, bis keine Kante groesser als max_edge ist
    (Manifestfeld `max_edge`, z. B. Krea 2 Raw: hoechstens 1024 px je Seite)."""
    if not max_edge or max(w, h) <= max_edge:
        return w, h
    f = max_edge / max(w, h)
    return max(STEP, int(w * f) // STEP * STEP), max(STEP, int(h * f) // STEP * STEP)


def _legacy():
    return {(r, t) for r, d in FORMATS.items() for t in d}


def describe() -> dict:
    """Fuer die Oberflaeche: alle Seitenverhaeltnisse mit Groessenstufen."""
    ratios = []
    for r, label in RATIOS.items():
        sizes = []
        for t, (name, _mp) in TIERS.items():
            w, h = size_for(r, t)
            sizes.append({"id": t, "label": f"{name} {w}×{h}", "w": w, "h": h, "mp": round(w * h / 1e6, 2),
                          "expert_only": w * h / 1e6 > MAX_MP})
        ratios.append({"id": r, "label": label, "sizes": sizes})
    return {"ratios": ratios, "limits": {"min": MIN_EDGE, "max": MAX_EDGE, "step": STEP,
                                         "max_mp": MAX_MP, "max_mp_expert": MAX_MP_EXPERT}}
