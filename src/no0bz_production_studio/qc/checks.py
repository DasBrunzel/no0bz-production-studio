"""Weitere Qualitaetspruefungen neben der Gesichtsmetrik (Phase 4): Ausgabeformat, Bildfehler (Schaerfe,
Belichtung) und Referenzvergleiche fuer Ort, Objekt, Kleidung, Licht und Stil.

Alles sind **Hinweise** fuer den Benutzer: keine automatische Freigabe, Ablehnung oder Korrektur.
Statuswerte: ok | unsicher | abweichung | nicht_geprueft.
"""
from pathlib import Path

OK, UNSURE, DEVIATION, SKIPPED = "ok", "unsicher", "abweichung", "nicht_geprueft"

# Schwellen: Bildfehler an den vorhandenen Ergebnisbildern kalibriert (docs/QC_ERWEITERT.md);
# Referenzvergleiche vorlaeufig, siehe dort.
SHARP_LOW = 40.0      # Varianz des Laplace-Bildes (Graustufen, lange Seite 1024): darunter unscharf
SHARP_UNSURE = 100.0
CLIP_FRACTION = 0.5   # Anteil reiner Schwarz-/Weisswerte; Stile mit weissem Hintergrund liegen bis 0,74
MIN_STD = 12.0        # Standardabweichung der Helligkeit: darunter fast einfarbig
ASPECT_TOL = 0.015    # relative Abweichung des Seitenverhaeltnisses


def _row(area: str, status: str, hint: str = "", **values) -> dict:
    return {"area": area, "status": status, "hint": hint, **values}


def _gray(path, max_side: int = 1024):
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("L")
        s = max_side / max(im.size)
        if s < 1:
            im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        return np.asarray(im, dtype=np.float32)


def check_format(path, width: int | None = None, height: int | None = None, fmt: str | None = None) -> dict:
    """Seitenverhaeltnis gegen den Auftrag (Breite/Hoehe) oder gegen ein Format wie "16:9"."""
    from PIL import Image
    with Image.open(path) as im:
        w, h = im.size
    want = None
    if width and height:
        want = width / height
    elif fmt and ":" in fmt:
        try:
            a, b = fmt.split(":", 1)
            want = float(a) / float(b)
        except ValueError:
            want = None
    if want is None:
        return _row("Ausgabeformat", SKIPPED, "Kein Zielformat bekannt.", size=[w, h])
    got = w / h
    dev = abs(got - want) / want
    if dev > ASPECT_TOL:
        return _row("Ausgabeformat", DEVIATION, f"Seitenverhaeltnis {got:.3f} statt {want:.3f}.", size=[w, h], deviation=round(dev, 4))
    return _row("Ausgabeformat", OK, "", size=[w, h], deviation=round(dev, 4))


def check_defects(path) -> list[dict]:
    """Schaerfe (Laplace-Varianz) und Belichtung (Beschneidung, Kontrast). Ein ganzes Bild, keine Fehlerstellen."""
    import numpy as np
    g = _gray(path)
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    sharp = float(lap.var())
    if sharp < SHARP_LOW:
        s1 = _row("Schaerfe", DEVIATION, "Das Bild wirkt sehr weich oder verwaschen.", value=round(sharp, 1))
    elif sharp < SHARP_UNSURE:
        s1 = _row("Schaerfe", UNSURE, "Das Bild ist eher weich (kann Absicht sein, z. B. Nebel oder Tiefenunschaerfe).", value=round(sharp, 1))
    else:
        s1 = _row("Schaerfe", OK, "", value=round(sharp, 1))
    clipped = float(((g <= 5) | (g >= 250)).mean())
    std = float(g.std())
    if std < MIN_STD:
        s2 = _row("Belichtung", DEVIATION, "Das Bild ist fast einfarbig (kaum Kontrast).", clipped=round(clipped, 3), contrast=round(std, 1))
    elif clipped > CLIP_FRACTION:
        s2 = _row("Belichtung", UNSURE, f"{clipped:.0%} der Pixel sind rein schwarz oder weiss (bei Stilen mit weissem Hintergrund Absicht).", clipped=round(clipped, 3), contrast=round(std, 1))
    else:
        s2 = _row("Belichtung", OK, "", clipped=round(clipped, 3), contrast=round(std, 1))
    return [s1, s2]


# Referenzvergleich per CLIP (Kosinus der Bildvektoren). Nur der Ortsvergleich ist kalibriert: gleiche Szene 0,89-0,99,
# andere Szenen 0,50-0,79 (docs/QC_ERWEITERT.md). Objekt/Kleidung (Bestausschnitt) trennten im Test nicht
# (passend 0,59, unpassend 0,49-0,64): Wert wird gezeigt, aber kein Urteil gefaellt.
CLIP_THRESHOLDS = {"location": (0.80, 0.88)}
CLIP_VALUE_ONLY = {"object", "outfit"}
TILE_ROLES = {"object", "outfit"}   # kleine Teile im Bild: bester Ausschnitt statt Gesamtbild
SUGGESTION = {
    "location": "Location durch gezieltes Inpainting korrigieren (Workflow Segment-Swap mit der Ort-Referenz), Charakterbereich unveraendert lassen.",
    "object": "Objekt gezielt ersetzen (Workflow Segment-Swap, Segment = Objektname).",
    "outfit": "Kleidung per Edit mit der Outfit-Referenz neu setzen (Klein 9B Edit) oder Segment-Swap auf die Kleidung.",
    "lighting": "Licht ueber eine neue Erzeugung mit Licht-Referenz oder Prompt angleichen.",
    "style": "Stil ueber Refine oder neue Erzeugung mit Stil-Referenz angleichen.",
}


def _tiles(path):
    """Gesamtbild plus 2x2- und 3x3-Ausschnitte (Quadrate, ueberlappend) als PIL-Bilder."""
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB")
        w, h = im.size
        out = [im.copy()]
        for n in (2, 3):
            side = max(1, round(min(w, h) * (1.0 if n == 2 else 0.6)))
            xs = [round(i * (w - side) / (n - 1)) for i in range(n)]
            ys = [round(i * (h - side) / (n - 1)) for i in range(n)]
            out += [im.crop((x, y, x + side, y + side)) for y in ys for x in xs]
        return out


def color_stats(path) -> dict:
    """Mittlere Helligkeit, Kontrast, mittlere Sattigung und mittlere Farbe (RGB) fuer Licht-/Stilvergleiche."""
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((256, 256))
        a = np.asarray(im, dtype=np.float32) / 255.0
        hsv = np.asarray(im.convert("HSV"), dtype=np.float32) / 255.0
    lum = a.mean(axis=2)
    return {"brightness": float(lum.mean()), "contrast": float(lum.std()), "saturation": float(hsv[..., 1].mean()),
            "mean_rgb": [float(x) for x in a.reshape(-1, 3).mean(axis=0)]}


def compare_color(gen: dict, ref: dict) -> float:
    """Abstand 0..1 (klein = aehnlich): Helligkeit, Kontrast, Saettigung, mittlere Farbe."""
    import numpy as np
    d = [abs(gen["brightness"] - ref["brightness"]), abs(gen["contrast"] - ref["contrast"]) * 2,
         abs(gen["saturation"] - ref["saturation"]), float(np.abs(np.array(gen["mean_rgb"]) - np.array(ref["mean_rgb"])).mean())]
    return float(sum(d) / len(d))


COLOR_THRESHOLDS = (0.10, 0.20)   # Abstand: <= 0,10 passt, <= 0,20 unsicher, sonst Abweichung (vorlaeufig)


def check_reference(embedder, generated, references: list[dict]) -> list[dict]:
    """Vergleicht das Ergebnis mit Referenzen: location (CLIP, Urteil), object/outfit (CLIP, nur Wert), lighting/style (Farbwerte, grob).

    `references`: [{"role", "path", "name"}]. Rolle character gehoert zur Gesichtsmetrik und wird hier uebersprungen.
    `embedder`: Objekt mit `embed(list)` (Classifier). Ergebnis: eine Zeile je Referenz.
    """
    rows = []
    tiles = None
    gen_emb = None
    for r in references:
        role, name = r.get("role"), r.get("name") or Path(r["path"]).stem
        if role == "character":
            continue
        base = {"role": role, "name": name, "reference": str(r["path"])}
        if role in CLIP_THRESHOLDS or role in CLIP_VALUE_ONLY:
            if gen_emb is None:
                tiles = _tiles(generated)
                gen_emb = embedder.embed(tiles)
            ref_emb = embedder.embed([r["path"]])[0]
            sims = gen_emb @ ref_emb
            sim = float(sims[1:].max() if role in TILE_ROLES else sims[0])
            method = "clip" + ("-tiles" if role in TILE_ROLES else "")
            if role in CLIP_VALUE_ONLY:
                rows.append(_row("Referenz", SKIPPED, "Der Bildvergleich ist fuer kleine Objekte/Kleidung nicht belastbar; Wert nur zur Information, bitte per Sicht pruefen.",
                                 similarity=round(sim, 4), method=method, **base))
                continue
            low, high = CLIP_THRESHOLDS[role]
            status = OK if sim >= high else (UNSURE if sim >= low else DEVIATION)
            hint = "" if status == OK else SUGGESTION[role]
            rows.append(_row("Referenz", status, hint, similarity=round(sim, 4), method=method, **base))
        elif role in ("lighting", "style"):
            dist = compare_color(color_stats(generated), color_stats(r["path"]))
            lo, hi = COLOR_THRESHOLDS
            status = OK if dist <= lo else (UNSURE if dist <= hi else DEVIATION)
            hint = "" if status == OK else SUGGESTION[role]
            rows.append(_row("Referenz", status, hint, distance=round(dist, 4), method="color", **base))
        else:
            rows.append(_row("Referenz", SKIPPED, f"Rolle {role} wird nicht verglichen.", **base))
    return rows


def quality_check(generated, references: list[dict] | None = None, embedder=None, width=None, height=None, fmt=None) -> dict:
    """Gesamtbericht ohne Gesichtsmetrik: Format, Bildfehler, Referenzvergleiche. Kein Eingriff, keine Freigabe."""
    checks = [check_format(generated, width, height, fmt), *check_defects(generated)]
    refs = [r for r in (references or []) if r.get("role") != "character"]
    if refs and embedder is None:
        checks += [_row("Referenz", SKIPPED, "Bilderkennung (CLIP) nicht eingerichtet.", role=r.get("role"), name=r.get("name") or Path(r["path"]).stem) for r in refs]
    elif refs:
        checks += check_reference(embedder, generated, refs)
    worst = DEVIATION if any(c["status"] == DEVIATION for c in checks) else (
        UNSURE if any(c["status"] == UNSURE for c in checks) else OK)
    return {"generated": str(generated), "overall": worst, "checks": checks,
            "suggestions": sorted({c["hint"] for c in checks if c["status"] in (DEVIATION, UNSURE) and c.get("hint") and c["area"] == "Referenz"})}
