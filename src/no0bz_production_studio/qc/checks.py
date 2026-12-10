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


SIZE_FROM_HINT = {
    "reference1": "Dieser Workflow übernimmt die Größe von Referenzbild 1 oder legt sie selbst fest; das gewählte Format gilt hier nicht.",
    "workflow": "Dieser Workflow legt seine Ausgabegröße selbst fest (z. B. Video, Bogen, Stilübertragung); das gewählte Format gilt hier nicht.",
}


def check_format(path, width: int | None = None, height: int | None = None, fmt: str | None = None,
                 size_from: str | None = None) -> dict:
    """Seitenverhaeltnis gegen den Auftrag (Breite/Hoehe) oder gegen ein Format wie "16:9".

    `size_from` ist die gleichnamige Eigenschaft des Workflows im Manifest. Nur bei "format" (oder unbekannt)
    richtet sich die Ausgabe nach dem gewaehlten Format; sonst ist das Format im Sidecar nur der Standardwert der
    Oberflaeche und wird nicht geprueft (Messung 2026-12-10: alle 53 Abweichungen kamen von solchen Workflows)."""
    from PIL import Image
    with Image.open(path) as im:
        w, h = im.size
    if size_from and size_from != "format":
        return _row("Ausgabeformat", SKIPPED, SIZE_FROM_HINT.get(size_from, "Dieser Workflow legt seine Ausgabegröße selbst fest."),
                    size=[w, h], size_from=size_from)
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
        return _row("Ausgabeformat", DEVIATION, "Seitenverhältnis " + f"{got:.3f}".replace(".", ",") + " statt " + f"{want:.3f}".replace(".", ",") + ".", size=[w, h], deviation=round(dev, 4))
    return _row("Ausgabeformat", OK, "", size=[w, h], deviation=round(dev, 4))


def check_defects(path) -> list[dict]:
    """Schaerfe (Laplace-Varianz) und Belichtung (Beschneidung, Kontrast). Ein ganzes Bild, keine Fehlerstellen."""
    import numpy as np
    g = _gray(path)
    lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    sharp = float(lap.var())
    if sharp < SHARP_LOW:
        s1 = _row("Schaerfe", DEVIATION, "Das Bild wirkt sehr weich oder verwaschen (glatte, einfarbige Flächen und flache Zeichenstile "
                  "erreichen diesen Wert auch ohne Fehler).", value=round(sharp, 1))
    elif sharp < SHARP_UNSURE:
        s1 = _row("Schaerfe", UNSURE, "Das Bild ist eher weich (kann Absicht sein, z. B. Nebel oder Tiefenunschärfe).", value=round(sharp, 1))
    else:
        s1 = _row("Schaerfe", OK, "", value=round(sharp, 1))
    clipped = float(((g <= 5) | (g >= 250)).mean())
    std = float(g.std())
    if std < MIN_STD:
        s2 = _row("Belichtung", DEVIATION, "Das Bild ist fast einfarbig (kaum Kontrast).", clipped=round(clipped, 3), contrast=round(std, 1))
    elif clipped > CLIP_FRACTION:
        s2 = _row("Belichtung", UNSURE, f"{clipped:.0%} der Pixel sind rein schwarz oder weiß (bei Stilen mit weißem Hintergrund Absicht).", clipped=round(clipped, 3), contrast=round(std, 1))
    else:
        s2 = _row("Belichtung", OK, "", clipped=round(clipped, 3), contrast=round(std, 1))
    return [s1, s2]


BLOCK_UNSURE = 1.25    # Kantenstaerke an 8x8-Blockgrenzen / innerhalb der Bloecke (Originale: Median 1,00, max 1,43)
BLOCK_DEVIATION = 2.0  # entspricht etwa JPEG-Qualitaet 30 und schlechter


def check_compression(path) -> dict:
    """JPEG-Blockraster: Verhaeltnis der Kantenstaerke an 8x8-Blockgrenzen zu der innerhalb der Bloecke (Originalaufloesung,
    mittlerer Ausschnitt bis 1024 px). Kalibriert an 60 Ergebnisbildern: Original p95 1,06; JPEG q60 ab 1,24, q30 ab 1,45, q8 ab 2,2.
    Rauschen wird bewusst nicht geprueft (Originale bis 8 auf der Schaetzskala, kuenstliches Rauschen 4-8: nicht trennbar)."""
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        g = np.asarray(im.convert("L"), dtype=np.float32)
    h, w = g.shape
    if min(h, w) < 64:
        return _row("Kompression", SKIPPED, "Bild zu klein.")
    ch, cw = min(h, 1024), min(w, 1024)
    y0, x0 = ((h - ch) // 2) // 8 * 8, ((w - cw) // 2) // 8 * 8
    g = g[y0:y0 + ch, x0:x0 + cw]
    ratio = 0.0
    for a in (g, g.T):
        d = np.abs(np.diff(a, axis=1))
        m = np.arange(d.shape[1]) % 8 == 7
        ratio = max(ratio, float(d[:, m].mean() / max(d[:, ~m].mean(), 1e-6)))
    if ratio > BLOCK_DEVIATION:
        return _row("Kompression", DEVIATION, "Deutliche JPEG-Blockartefakte (Raster sichtbar); wurde das Bild stark komprimiert oder neu gespeichert?", value=round(ratio, 3))
    if ratio > BLOCK_UNSURE:
        return _row("Kompression", UNSURE, "Leichte JPEG-Blockartefakte erkennbar.", value=round(ratio, 3))
    return _row("Kompression", OK, "", value=round(ratio, 3))


TEXT_CONF = 70.0   # Tesseract-Konfidenz je Wort; nur Woerter mit mindestens 3 Buchstaben zaehlen


def _tesseract_words(exe, lang, im) -> list[str]:
    """Woerter mit Konfidenz >= TEXT_CONF und mindestens 3 Buchstaben aus einem PIL-Bild (Seitenmodus 11)."""
    import csv
    import io
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "t.png"
        im.save(tmp)
        out = subprocess.run([exe, str(tmp), "stdout", "-l", lang, "--psm", "11", "tsv"], capture_output=True, text=True, timeout=60).stdout
    words = []
    for r in csv.DictReader(io.StringIO(out), delimiter="\t", quoting=csv.QUOTE_NONE):
        t = (r.get("text") or "").strip()
        try:
            conf = float(r.get("conf") or -1)
        except ValueError:
            continue
        if conf >= TEXT_CONF and sum(ch.isalpha() for ch in t) >= 3:
            words.append(t)
    return words


VISION_PROMPT = ("Is there any readable or garbled lettering on signs, shop fronts, posters, labels, screens or objects (also single letters)? "
                 "Reply as JSON {\"text_found\": bool, \"items\": [..]} with at most 5 items. Do not reason step by step; answer immediately.")


def _loopback(url: str) -> bool:
    from urllib.parse import urlparse
    try:
        return urlparse(url).hostname in ("127.0.0.1", "localhost", "::1")
    except ValueError:
        return False


VISION_KEEP_ALIVE = "10m"   # so lange bleibt das Bildmodell nach einer Pruefung geladen (schnellere Folgepruefungen)


def unload_vision(url: str, model: str) -> bool:
    """Entlaedt das Bildmodell aus dem Grafikspeicher (Ollama keep_alive 0). Nur Loopback; Fehler werden ignoriert. True = Anfrage kam an."""
    import json
    import urllib.request
    if not model or not _loopback(url):
        return False
    try:
        req = urllib.request.Request(url.rstrip("/") + "/api/generate", json.dumps({"model": model, "keep_alive": 0}).encode(), {"Content-Type": "application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=3):
            return True
    except Exception:
        return False


def vision_text(path, url: str, model: str, timeout: float = 150) -> list[str] | None:
    """Text im Bild per lokalem Vision-Sprachmodell (Ollama). Gibt die gefundenen Texte zurueck (leer = keiner) oder None, wenn das
    Modell nicht erreichbar ist oder keine lesbare Antwort liefert. Das Bild geht nur an eine Loopback-Adresse; das Modell wird danach
    nach VISION_KEEP_ALIVE entladen; beim Start eines ComfyUI-Auftrags entlaedt das Studio es sofort (`unload_vision`), damit der
    Grafikspeicher frei ist."""
    import base64
    import io
    import json
    import urllib.request
    from PIL import Image
    if not _loopback(url) or "cloud" in model.lower():
        return None
    with Image.open(path) as im:
        im = im.convert("RGB")
        s = 1280 / max(im.size)
        if s < 1:
            im = im.resize((round(im.width * s), round(im.height * s)))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=92)
    body = {"model": model, "stream": False, "keep_alive": VISION_KEEP_ALIVE, "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 3000},
            "messages": [{"role": "user", "content": VISION_PROMPT, "images": [base64.b64encode(buf.getvalue()).decode()]}]}
    try:
        req = urllib.request.Request(url.rstrip("/") + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout) as r:
            content = json.load(r)["message"]["content"].strip().strip("`").removeprefix("json").strip()
        data = json.loads(content)
    except Exception:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("text_found"), bool):
        return None
    items = [str(x).strip()[:40] for x in (data.get("items") or []) if str(x).strip()] if data["text_found"] else []
    return list(dict.fromkeys(items))[:8]


def check_text(path, vision: dict | None = None) -> dict:
    """Text- und Beschriftungsreste per Tesseract. Erst das ganze Bild (lange Seite 1280); findet es nichts, ein zweiter Durchgang
    mit 3x3 ueberlappenden, vergroesserten Kacheln (findet kleinere Schrift, ca. 3 s). Nur ein Hinweis, nur Woerter mit mindestens
    3 Buchstaben: einzelne Buchstaben und verzerrte Schilderschrift werden meist NICHT erkannt (Lockerung der Regel brachte an
    echten Bildern Fehlalarme, 5 von 30). Die Sprachdatei `eng` brachte gegenueber `afr` keine Verbesserung (nachgemessen).
    Ohne Tesseract "nicht geprueft".

    `vision` ({"url", "model"}): ist ein lokales Vision-Modell (Ollama) eingestellt und antwortet es, ersetzt es Tesseract: am Testsatz
    (72 Bilder, qwen3-vl:4b) 5/5 bekannte Buchstaben, 11/12 Schilder, kein Fehlalarm an 16 sauberen Requisiten, aber 2-17 s je Bild."""
    if vision and vision.get("model"):
        items = vision_text(path, vision.get("url", ""), vision["model"])
        if items:
            return _row("Text", UNSURE, "Mögliche Texte im Bild: " + ", ".join(items[:5]) + ". Bitte prüfen (das Bildmodell kann sich irren).", words=items, method="vision")
        if items is not None:
            return _row("Text", OK, "Das Bildmodell sieht keinen Text.", method="vision")
    import shutil
    import subprocess
    from PIL import Image, ImageOps
    exe = shutil.which("tesseract")
    if not exe:
        return _row("Text", SKIPPED, "Texterkennung (Tesseract) nicht eingerichtet.")
    langs = subprocess.run([exe, "--list-langs"], capture_output=True, text=True).stdout.split()
    lang = "eng" if "eng" in langs else ("afr" if "afr" in langs else None)   # nur lateinische Schrift noetig
    if lang is None:
        return _row("Text", SKIPPED, "Keine lateinische Tesseract-Sprachdatei installiert.")
    try:
        with Image.open(path) as im:
            im = im.convert("RGB")
            s = 1280 / max(im.size)
            whole = im.resize((round(im.width * s), round(im.height * s))) if s < 1 else im.copy()
            words = _tesseract_words(exe, lang, whole)
            if not words:
                big = im.resize((round(im.width * 1920 / max(im.size)), round(im.height * 1920 / max(im.size)))) if max(im.size) > 1920 else im
                g = ImageOps.grayscale(big)
                w, h = g.size
                tw, th = round(w / 3 * 1.25), round(h / 3 * 1.25)
                for i in range(3):
                    for j in range(3):
                        x, y = round(i * (w - tw) / 2), round(j * (h - th) / 2)
                        t = g.crop((x, y, x + tw, y + th))
                        k = 900 / max(t.size)
                        words += _tesseract_words(exe, lang, t.resize((round(t.width * k), round(t.height * k))).convert("RGB"))
    except subprocess.TimeoutExpired:
        return _row("Text", SKIPPED, "Texterkennung abgebrochen (Zeitgrenze).")
    words = list(dict.fromkeys(words))
    if words:
        return _row("Text", UNSURE, "Mögliche Textreste im Bild: " + ", ".join(words[:5]) + ". Bitte prüfen (Beschriftungen, Schilder, Logos).", words=words[:10])
    return _row("Text", OK, "Keine deutlichen Textreste gefunden (einzelne Buchstaben, kleine oder verzerrte Schrift werden oft nicht erkannt).")


MASK_MAX_OBJECTS = 8   # SAM3 liefert ohne Angabe nur EIN Objekt je Stichwort; "sign:8" erlaubt bis zu 8 (ComfyUI sam3_clip._parse_prompts)


def mask_terms(segment: str) -> list[str]:
    """Stichwoerter fuer die Maske aus der Eingabe des Benutzers: Komma-getrennt, ohne Anfuehrungszeichen, Klammern und ":N"."""
    import re
    out = []
    for part in segment.replace("(", " ").replace(")", " ").split(","):
        t = " ".join(re.sub(r"\s*:\s*[\d.]+\s*$", "", part).replace('"', " ").replace("'", " ").split())
        if t and t not in out:
            out.append(t)
    return out[:4]


def sam3_mask_prompt(segment: str, max_objects: int = MASK_MAX_OBJECTS) -> str:
    """Maskentext fuer SAM3: jedes Stichwort mit hoechstens `max_objects` Treffern, z. B. "sign:8, poster:8".

    Bei einem Treffer ohne ":1": ComfyUI reicht ein einzelnes "chair:1" sonst samt ":1" an den Text-Encoder weiter
    (`sam3_clip.SAM3TokenizerWrapper`), und SAM3 findet nichts (Test 2026-12-10)."""
    return ", ".join(t if max_objects == 1 else f"{t}:{max_objects}" for t in mask_terms(segment))


def text_clean_prompt(segment: str, text: str = "") -> str:
    """Prompt fuer den Korrekturlauf "Schrift entfernen/ersetzen" (`qwen.segment_clean.1`). Ohne `text` wird die Schrift auf dem
    Bildteil entfernt, mit `text` durch genau diesen Text ersetzt. Beides wirkt nur im Maskenbereich (SAM3 auf `segment`)."""
    terms = mask_terms(segment)
    each = " or ".join(terms) if terms else "sign"
    segment = " and ".join(f"{t}s" if not t.endswith("s") else t for t in terms) if len(terms) > 1 else (terms[0] if terms else "sign")
    text = " ".join(text.split()).replace('"', "")
    if text:
        # Nur die Hauptzeile, Rest bleibt: Mit "all lettering" schrieb Qwen im 1-MP-Ausschnitt (1.2.0) den Text in jede grosse
        # Zeile, z. B. "JAZZ NIGHT" oben und unten auf dem Plakat (5 von 5 Seeds; 1.1.0 mit gleicher Maske nie; Test 2026-12-10).
        # Ein zusaetzliches 'Write "X" only once' nannte den Text zweimal und brachte ihn klein als Unterzeile (4 von 5 Seeds).
        return (f'Replace only the main headline on each {each} with the text "{text}" in a clean, legible font that fits the {segment}. '
                f"All other text on the {segment} stays exactly as it is. "
                f"Keep the {segment} with the same shape, color, material and lighting. Keep everything else unchanged.")
    return (f"Remove all text, letters, numbers and logos from the {segment}. The {segment} keeps its shape, color, material and "
            f"lighting, with a plain unprinted surface. Keep everything else unchanged.")


def check_composition(path, face_engine=None) -> dict:
    """Bildkomposition, soweit sich das zuverlaessig messen laesst: ist ein Gesicht am Bildrand abgeschnitten?

    Braucht die Gesichtserkennung (`FaceEngine`); ohne sie oder ohne erkanntes Gesicht "nicht geprueft".
    Gesichter unter 40 px werden nicht gewertet. Freie Komposition (Drittelregel o. Ae.) wird nicht bewertet.
    """
    if face_engine is None:
        return _row("Komposition", SKIPPED, "Gesichtserkennung nicht eingerichtet.")
    from PIL import Image
    with Image.open(path) as im:
        w, h = im.size
    faces = [f for f in face_engine.faces(str(path)) if min(f.bbox[2] - f.bbox[0], f.bbox[3] - f.bbox[1]) >= 40]
    if not faces:
        return _row("Komposition", SKIPPED, "Kein Gesicht erkannt; geprüft werden nur abgeschnittene Gesichter.")
    cut = []
    for i, f in enumerate(faces, 1):
        x0, y0, x1, y1 = f.bbox
        size = max(x1 - x0, y1 - y0)
        out = max(-x0, -y0, x1 - w, y1 - h)   # wie weit das Gesichtsrechteck ueber den Bildrand ragt
        if out > 0.08 * size:
            cut.append(i)
    if cut:
        return _row("Komposition", UNSURE, f"{len(cut)} von {len(faces)} Gesicht(ern) ragen über den Bildrand (abgeschnitten).", faces=len(faces), cut=cut)
    return _row("Komposition", OK, "", faces=len(faces), cut=[])


# Referenzvergleich per CLIP (Kosinus der Bildvektoren). Nur der Ortsvergleich ist kalibriert, seit 2026-12-10 an echten
# Ergebnissen (docs/QC_ERWEITERT.md, "Messung an echten Ergebnissen"): Wert = Maximum aus Gesamtbild und bestem Ausschnitt,
# weil eine Person im Vordergrund den Gesamtbild-Wert am richtigen Ort auf 0,60-0,81 drueckt (Ausschnitte 0,80-0,93).
# Passende Paare 0,79-0,99 (29), fremde Orte 0,43-0,84 (203; ueber 0,80 nur andere U-Bahnsteige). Objekt/Kleidung
# (Bestausschnitt) trennten im Test nicht (passend 0,59, unpassend 0,49-0,64): Wert wird gezeigt, aber kein Urteil gefaellt.
CLIP_THRESHOLDS = {"location": (0.80, 0.88)}
CLIP_VALUE_ONLY = {"object", "outfit"}
TILE_ROLES = {"object", "outfit"}   # kleine Teile im Bild: bester Ausschnitt statt Gesamtbild
BEST_OF_ROLES = {"location"}        # Maximum aus Gesamtbild und bestem Ausschnitt (Person verdeckt den Ort)
SUGGESTION = {
    "location": "Den Ort gezielt per Inpainting korrigieren (Segment-Swap mit der Ort-Referenz); der Charakterbereich bleibt unverändert.",
    "object": "Das Objekt gezielt ersetzen (Segment-Swap, Stichwort = Objektname).",
    "outfit": "Die Kleidung per Edit mit der Outfit-Referenz neu setzen (Klein 9B) oder per Segment-Swap ersetzen.",
    "lighting": "Das Licht über eine neue Erzeugung mit Licht-Referenz oder Prompt angleichen.",
    "style": "Den Stil über Refine oder eine neue Erzeugung mit Stil-Referenz angleichen.",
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
            if role in TILE_ROLES:
                sim, method = float(sims[1:].max()), "clip-tiles"
            elif role in BEST_OF_ROLES:
                sim, method = float(sims.max()), "clip-best"
            else:
                sim, method = float(sims[0]), "clip"
            if role in CLIP_VALUE_ONLY:
                rows.append(_row("Referenz", SKIPPED, "Der Bildvergleich ist für kleine Objekte und Kleidung nicht belastbar; der Wert dient nur zur Information, bitte selbst prüfen.",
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
            rows.append(_row("Referenz", SKIPPED, f"Die Rolle {role} wird nicht verglichen.", **base))
    return rows


def quality_check(generated, references: list[dict] | None = None, embedder=None, width=None, height=None, fmt=None, face_engine=None, vision: dict | None = None,
                  size_from: str | None = None) -> dict:
    """Gesamtbericht ohne Gesichtsmetrik: Format, Bildfehler, Referenzvergleiche. Kein Eingriff, keine Freigabe."""
    checks = [check_format(generated, width, height, fmt, size_from), *check_defects(generated), check_compression(generated), check_text(generated, vision), check_composition(generated, face_engine)]
    refs = [r for r in (references or []) if r.get("role") != "character"]
    if refs and embedder is None:
        checks += [_row("Referenz", SKIPPED, "Bilderkennung (CLIP) nicht eingerichtet.", role=r.get("role"), name=r.get("name") or Path(r["path"]).stem) for r in refs]
    elif refs:
        checks += check_reference(embedder, generated, refs)
    worst = DEVIATION if any(c["status"] == DEVIATION for c in checks) else (
        UNSURE if any(c["status"] == UNSURE for c in checks) else OK)
    return {"generated": str(generated), "overall": worst, "checks": checks,
            "suggestions": sorted({c["hint"] for c in checks if c["status"] in (DEVIATION, UNSURE) and c.get("hint") and c["area"] == "Referenz"})}
