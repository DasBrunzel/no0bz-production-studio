"""Gesichts-Korrektur: Gesicht ausschneiden, mit der Charakter-Referenz neu zeichnen lassen, weich zurueckblenden.

Ablauf: Ausschnitt um das markierte Gesicht (mit Umgebung) -> Qwen-Edit bzw. Klein 9B zeichnet das Gesicht nach der
Referenz -> Ergebnis wird auf die Ausschnittsgroesse gebracht, farblich angeglichen und mit weicher Maske zurueckgesetzt.
Das Original bleibt unveraendert; das Ergebnis wird als NEUES Bild abgelegt (Status "ungeprueft").
"""
from dataclasses import dataclass, field
from pathlib import Path

PROMPTS = {
    "flux2_9b": ("Replace the face of the person in image 1 with the face of the person in image 2. Keep everything else unchanged: "
                 "head angle, expression, lighting, skin tone and hair."),
}
# Nur Klein 9B: Qwen uebernimmt das Framing der Referenz (Gesicht wurde riesig eingesetzt) und zeichnet im Prompt genannte
# Merkmale (Bart, Brille) dazu (Tests 2026-11-30). Im Standardtext deshalb keine solchen Merkmale nennen.
WORKFLOWS = {"flux2_9b": "flux2_9b.multiref.2"}


@dataclass
class FaceFixRequest:
    path: str                      # Ergebnispfad relativ zum Ergebnisordner
    index: int                     # Gesichtsnummer (links->rechts)
    key: str                       # Karten-Schluessel des Charakters
    ref_file: str | None = None    # Bild aus der Karte (Standard: bestes passendes)
    engine: str = "flux2_9b"       # nur flux2_9b
    seed: int | None = None
    note: str | None = None        # Zusatzanweisung des Benutzers (z. B. 'sie traegt keine Brille')
    kind: str = field(default="face_fix", init=False)


def crop_box(size: tuple[int, int], bbox, ctx: float = 2.6, min_side: int = 160) -> tuple[int, int, int, int]:
    """Quadratischer Ausschnitt um das Gesicht (Seite = ctx x Gesichtsgroesse), an den Bildrand geschoben."""
    w, h = size
    x1, y1, x2, y2 = bbox
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    side = int(max(min_side, ctx * max(x2 - x1, y2 - y1)))
    side = min(side, w, h)
    x0 = int(round(cx - side / 2))
    y0 = int(round(cy - side / 2))
    x0 = max(0, min(x0, w - side))
    y0 = max(0, min(y0, h - side))
    return x0, y0, x0 + side, y0 + side


def feather_mask(size: tuple[int, int], face_in_crop, grow: float = 1.3):
    """Weiche elliptische Maske (L, 0-255) um das Gesicht im Ausschnitt."""
    import numpy as np
    from PIL import Image, ImageFilter
    w, h = size
    x1, y1, x2, y2 = face_in_crop
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    rx, ry = (x2 - x1) / 2 * grow, (y2 - y1) / 2 * grow * 1.1
    yy, xx = np.mgrid[0:h, 0:w]
    inside = (((xx - cx) / max(rx, 1)) ** 2 + ((yy - cy) / max(ry, 1)) ** 2) <= 1.0
    m = Image.fromarray((inside * 255).astype("uint8"), "L")
    return m.filter(ImageFilter.GaussianBlur(radius=max(2, 0.22 * (x2 - x1))))


def match_colors(fixed, original, mask):
    """Mittelwert/Streuung je Kanal im Maskenbereich an das Original angleichen (verhindert Farbspruenge an der Naht)."""
    import numpy as np
    from PIL import Image
    f = np.asarray(fixed.convert("RGB"), dtype=np.float32)
    o = np.asarray(original.convert("RGB"), dtype=np.float32)
    m = np.asarray(mask, dtype=np.float32) > 200
    if m.sum() < 50:
        return fixed
    out = f.copy()
    for c in range(3):
        fm, fs = f[..., c][m].mean(), f[..., c][m].std() + 1e-3
        om, os_ = o[..., c][m].mean(), o[..., c][m].std() + 1e-3
        out[..., c] = (f[..., c] - fm) * min(max(os_ / fs, 0.7), 1.4) + om
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"), "RGB")


def blend_back(original, fixed, box, face_bbox):
    """Korrigierten Ausschnitt `fixed` (beliebige Groesse) weich ins Original einsetzen. Gibt ein neues Bild zurueck."""
    from PIL import Image
    x0, y0, x1, y1 = box
    side = (x1 - x0, y1 - y0)
    fixed = fixed.convert("RGB").resize(side, Image.LANCZOS)
    orig_crop = original.convert("RGB").crop(box)
    fb = (face_bbox[0] - x0, face_bbox[1] - y0, face_bbox[2] - x0, face_bbox[3] - y0)
    mask = feather_mask(side, fb)
    fixed = match_colors(fixed, orig_crop, mask)
    merged = Image.composite(fixed, orig_crop, mask)
    out = original.convert("RGB").copy()
    out.paste(merged, (x0, y0))
    return out
