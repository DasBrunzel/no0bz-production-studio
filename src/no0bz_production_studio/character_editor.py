"""Charakter-Editor, Stufe 1: Referenzpaket aus einem Foto (Charakterbogen, Close-ups, Ausdruecke), Schritt fuer Schritt.

Entwurf und Messwerte: docs/CHARAKTER_EDITOR.md. Dieses Modul enthaelt nur die Logik ohne Webserver: Schritt-Definitionen, Prompts im
H3-Format (aus dem AusBoss-Workflow nachgebaut), Eingabepruefung und den Zustand je Karte (`editor.json` in der Kartenmappe).
Jeder Schritt ist ein Auftrag in der Warteschlange; ein Ergebnis gilt erst nach Klick des Benutzers als freigegeben.
"""
import json
import os
import re
from pathlib import Path

from .errors import StudioError

FILE = "editor.json"
MAX_TEXT = 200
DEFAULT_BACKGROUND = "one plain white studio backdrop with soft even light"
DEFAULT_EXPRESSIONS = ["calm, relaxed face", "big, warm smile", "surprised, raised eyebrows", "annoyed, slight frown"]

STEPS = {
    "sheet": {"title": "Charakterbogen", "workflow": "h3.charsheet.1", "needs": None, "minutes": 8, "group": "Referenzpaket",
              "text": "Vier Ansichten (vorn, Dreiviertel, Seite, hinten) in einem Bild, 3072 x 1536."},
    "closeups": {"title": "Close-ups", "workflow": "h3.charsheet_closeups.2", "needs": "sheet", "minutes": 6, "group": "Referenzpaket",
                 "text": "Kopf und Schultern in vier Ansichten, braucht den freigegebenen Charakterbogen."},
    "expressions": {"title": "Ausdruecke", "workflow": "h3.charsheet_closeups.2", "needs": "sheet", "minutes": 6, "group": "Referenzpaket",
                    "text": "Vier Gesichtsausdruecke nebeneinander, braucht den freigegebenen Charakterbogen."},
}

SHEET = ("subject_definitions:\n<Subject 1> is the person in <Picture 1>: the same face, hair, skin, body, clothing and accessories.{d1}\n\n"
         "summary:\n[reference generation] static image of a character turnaround sheet: four photographs of <Subject 1> side by side, in the photographic style of <Picture 1>.\n\n"
         "retention_analysis:\n<Subject 1>: fully_preserved - face, hair, skin, clothing and accessories exactly as in <Picture 1>, identical in all four views.\n\n"
         "detailed_description:\nThe target video is a static image: a turnaround sheet of <Subject 1>, four views in one row, each the same size, separated, never overlapping, on {bg}.\n\n"
         "[Shot 1] static image. Live-action photograph. Sharp focus, natural skin texture, fine detail in the hair and the fabric.{d2}\n"
         "1. On the far left: <Subject 1> straight from the front, facing the camera.\n"
         "2. Second: <Subject 1> in a three-quarter view from their left side, the face turned toward the left edge of the picture.\n"
         "3. Third: <Subject 1> in a strict side profile at exactly 90 degrees from their left side, the nose pointing to the left edge of the picture, the far arm and far leg hidden behind the near ones, the face seen edge-on.\n"
         "4. On the far right: <Subject 1> straight from behind: the back of the head and the back are visible, the face is not.\n"
         "<Subject 1> holds the same relaxed standing pose in all four views, framed the same way in each, from the top of the head down to the same point as in <Picture 1>.\n\n"
         "overall_soundscape:\nN/A\n\nnon_diegetic_music:\nN/A")

_CLOSE_HEAD = ("subject_definitions:\n<Subject 1> is the person in <Picture 1> and <Picture 2>: the same face, hair, skin, body, clothing and accessories. "
               "<Picture 2> shows them from the front, the side and the back.\n\n")
CLOSEUPS = (_CLOSE_HEAD +
            "summary:\n[reference generation] static image of four close-up photographs of the head and shoulders of <Subject 1> side by side, in the photographic style of <Picture 1>.\n\n"
            "retention_analysis:\n<Subject 1>: fully_preserved - face, hair, skin, clothing and accessories exactly as in <Picture 1> and <Picture 2>, identical in all four views, with anything worn on the head kept on.\n\n"
            "detailed_description:\nThe target video is a static image: four close-ups of <Subject 1> in one row, each a square of the same size, separated, never overlapping, on {bg}.\n"
            "[Shot 1] static image. Live-action photograph. Sharp focus, natural skin texture, fine detail in the hair and the fabric. Each one shows the head and shoulders with space above the head, wide enough that everything <Subject 1> wears on the head fits inside the picture, also from behind.\n"
            "1. On the far left: the face straight from the front, looking at the camera.\n2. Second: the face in a three-quarter view, turned toward the left edge of the picture.\n"
            "3. Third: the face in a strict side profile, the nose pointing to the left edge of the picture.\n4. On the far right: the back of the head and the hair, the face is not visible.\n\n"
            "overall_soundscape:\nN/A\n\nnon_diegetic_music:\nN/A")
EXPRESSIONS = (_CLOSE_HEAD +
               "summary:\n[reference generation] static image of four close-up photographs of the head and shoulders of <Subject 1> side by side, each with another facial expression, in the photographic style of <Picture 1>.\n\n"
               "retention_analysis:\n<Subject 1>: fully_preserved - face, hair, skin, clothing and accessories exactly as in <Picture 1> and <Picture 2>, identical in all four, with anything worn on the head kept on. Only the expression changes.\n\n"
               "detailed_description:\nThe target video is a static image: four close-ups of <Subject 1> in one row, each a square of the same size, separated, never overlapping, on {bg}.\n"
               "[Shot 1] static image. Live-action photograph. Sharp focus, natural skin texture, fine detail in the hair and the fabric. Each one shows the head and shoulders from the front, looking at the camera, with space above the head, wide enough that everything <Subject 1> wears on the head fits inside the picture.\n"
               "1. On the far left: {e1}.\n2. Second: {e2}.\n3. Third: {e3}.\n4. On the far right: {e4}.\n\n"
               "overall_soundscape:\nN/A\n\nnon_diegetic_music:\nN/A")


def clean_text(value, what: str, allow_empty: bool = True) -> str:
    """Eine Zeile Freitext: ohne Zeilenumbrueche und Klammern (kein Eingriff in die Prompt-Struktur), begrenzte Laenge."""
    t = " ".join(str(value or "").split())
    if len(t) > MAX_TEXT:
        raise StudioError(f"{what}: hoechstens {MAX_TEXT} Zeichen.")
    if re.search(r"[{}<>\[\]]", t):
        raise StudioError(f"{what}: Klammern sind nicht erlaubt.")
    t = t.strip(" .")
    if not t and not allow_empty:
        raise StudioError(f"{what} fehlt.")
    return t


def _illustrated(text: str) -> str:
    """Kinder-/Jugend-Karten: Illustrationsstil der Referenz beibehalten, nie Foto-Stil."""
    for a, b in (("Live-action photograph. Sharp focus, natural skin texture, fine detail in the hair and the fabric.",
                  "Soft watercolor picture-book illustration in exactly the style of <Picture 1>, gentle colors, clean outlines."),
                 ("in the photographic style of <Picture 1>", "in the same watercolor illustration style as <Picture 1>"),
                 ("four photographs of", "four illustrations of"), ("four close-up photographs of", "four close-up illustrations of"),
                 ("The target video is a static image", "The target is a static picture")):
        text = text.replace(a, b)
    assert "photograph" not in text.lower() and "live-action" not in text.lower()
    return text


def build_prompt(step: str, background: str = "", details: str = "", expressions=None, youth: bool = False, illustration: bool = True) -> tuple[str, dict]:
    """Prompt und die zur Anzeige gespeicherten, geprueften Eingaben. `youth`: Kinder-/Jugend-Karte (strengere Textpruefung); `illustration`: Illustrationsstil beibehalten statt Foto-Stil."""
    if step not in STEPS:
        raise StudioError("Unbekannter Schritt.")
    from .character_draft import check_youth
    clean = (lambda v, what, allow_empty=True: (lambda t: (check_youth(t, what), t)[1])(clean_text(v, what, allow_empty))) if youth else clean_text
    bg = clean(background, "Hintergrund") or DEFAULT_BACKGROUND
    params = {"background": bg}
    if step == "sheet":
        det = clean(details, "Was das Foto nicht zeigt")
        params["details"] = det
        d1 = f" <Subject 1> also has these details: {det}." if det else ""
        d2 = f" In every view where they can be seen, <Subject 1> has these details: {det}." if det else ""
        text = SHEET.format(d1=d1, d2=d2, bg=bg)
    elif step == "closeups":
        text = CLOSEUPS.format(bg=bg)
    else:
        exp = list(expressions or DEFAULT_EXPRESSIONS)
        if len(exp) != 4:
            raise StudioError("Vier Ausdruecke angeben.")
        exp = [clean(e, f"Ausdruck {i}", allow_empty=False) for i, e in enumerate(exp, 1)]
        params["expressions"] = exp
        text = EXPRESSIONS.format(bg=bg, e1=exp[0], e2=exp[1], e3=exp[2], e4=exp[3])
    return (_illustrated(text) if youth and illustration else text), params


def load(folder: Path) -> dict:
    f = Path(folder) / FILE
    try:
        d = json.loads(f.read_text("utf-8")) if f.is_file() else {}
    except (ValueError, OSError):
        d = {}
    d.setdefault("version", 1)
    d.setdefault("photo", "")
    d.setdefault("steps", {})
    d.setdefault("videos", [])
    d.setdefault("upscales", {})
    return d


def save(folder: Path, data: dict) -> None:
    f = Path(folder) / FILE
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), "utf-8")
    os.replace(tmp, f)


def step_view(state: dict, step: str) -> dict:
    s = dict(state["steps"].get(step) or {})
    d = STEPS[step]
    needs = d["needs"]
    met = not needs or (state["steps"].get(needs) or {}).get("status") == "approved"
    return {"id": step, "title": d["title"], "text": d["text"], "minutes": d["minutes"], "needs": needs, "available": met,
            "status": s.get("status", "none"), "job": s.get("job"), "result": s.get("result"), "approved": s.get("approved"),
            "params": s.get("params") or {}, "error": s.get("error") or "", "seed": s.get("seed")}
