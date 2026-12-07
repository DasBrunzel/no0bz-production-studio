"""Referenzbogen fuer LTX-2.3 IC-LoRA Ingredients: 2 bis 4 Bilder zu einem Bogen im Seitenverhältnis des Clips.

Der Bogen wird als Standbild-Video an die LoRA gegeben. Ergebnis des Tests (docs/knowledge/modelltests.md): Er muss das
Seitenverhältnis des Clips haben und die Gesichter gross zeigen, sonst sinkt die Gesichtstreue deutlich.
Das Original-Bild wird nie veraendert; der Bogen ist eine neue Datei.
"""
from __future__ import annotations

from pathlib import Path

from .errors import WorkflowError

MIN_PANELS, MAX_PANELS = 2, 4
# Bogen-Groesse je Ausrichtung; Seitenverhaeltnis wie der Clip (768x448 bzw. 448x768, ca. 1,71)
SHEET_SIZES = {"landscape": (1728, 1008), "portrait": (1008, 1728)}
CLIP_SIZES = {"landscape": (768, 448), "portrait": (448, 768)}
FRAME_CHOICES = (49, 73, 97)  # 8*k+1 Bilder (24 je Sekunde): 2, 3 und 4 s


def orientation(vid_w: int, vid_h: int) -> str:
    return "portrait" if int(vid_h) > int(vid_w) else "landscape"


def grid(n: int, orient: str) -> tuple[int, int]:
    """(Spalten, Zeilen): 2 Bilder nebeneinander (Querformat) bzw. uebereinander (Hochformat), 3 und 4 Bilder als 2x2 (bei 3 bleibt ein Feld leer)."""
    if n == 2:
        return (2, 1) if orient == "landscape" else (1, 2)
    return (2, 2)


def build(paths: list[str], orient: str = "landscape"):
    """Gibt das Bogen-Bild (Pillow, RGB) zurueck. Bilder werden ohne Verzerrung und ohne Beschnitt in ihr Feld eingepasst."""
    from PIL import Image  # nur hier noetig

    if not MIN_PANELS <= len(paths) <= MAX_PANELS:
        raise WorkflowError(f"Der Referenzbogen braucht {MIN_PANELS} bis {MAX_PANELS} Bilder, erhalten: {len(paths)}.")
    if orient not in SHEET_SIZES:
        raise WorkflowError(f"Unbekannte Ausrichtung '{orient}'.")
    W, H = SHEET_SIZES[orient]
    cols, rows = grid(len(paths), orient)
    cw, ch = W // cols, H // rows
    images = []
    for p in paths:
        try:
            images.append(Image.open(p).convert("RGB"))
        except OSError as e:
            raise WorkflowError(f"Bild '{Path(p).name}' nicht lesbar: {e}") from None
    bg = images[0].getpixel((min(20, images[0].width - 1), min(20, images[0].height - 1)))  # Hintergrundfarbe aus der Ecke des ersten Bildes
    sheet = Image.new("RGB", (W, H), bg)
    for i, im in enumerate(images):
        s = min(cw / im.width, ch / im.height)
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        x = (i % cols) * cw + (cw - im.width) // 2
        y = (i // cols) * ch + (ch - im.height) // 2
        sheet.paste(im, (x, y))
    return sheet


def layout_text(n: int, orient: str) -> str:
    c, r = grid(n, orient)
    if (c, r) == (2, 1):
        return "two panels side by side"
    if (c, r) == (1, 2):
        return "two panels stacked on top of each other"
    return f"{n} panels in a 2x2 grid"


def compose_prompt(n: int, orient: str, character: str, scene: str) -> str:
    """Prompt im Format der Modellkarte: Bogen beschreiben, dann Zielszene."""
    character, scene = (character or "").strip(), (scene or "").strip()
    if not scene:
        raise WorkflowError("Die Szene (Zielbeschreibung) fehlt.")
    head = f"**Reference sheet with {layout_text(n, orient)}, all showing the same character:**"
    return (f"### Reference Sheet Description\n{head} {character or 'see the panels'}\n"
            f"### Target Description\n{scene}")
