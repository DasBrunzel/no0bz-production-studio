"""Charakter-Editor, Stufe 2: neue erfundene Figur aus einer Beschreibung (Varianten-Runden, Koerperbau-Regler, Karte anlegen).

Entwurf: docs/CHARAKTER_EDITOR.md. Nur Erwachsene (Alter ab 18), nur erfundene Figuren, nur jugendfreie Bilder. Ein Entwurf ist eine kleine
JSON-Datei im Datenordner (`<data_dir>/_charakter/<id>.json`); Bilder liegen als normale Ergebnisse im Datenordner. Waehlen und Fixieren
nur per Klick des Benutzers; es entsteht erst beim Fixieren eine Karte.
"""
import json
import os
import re
import uuid
from pathlib import Path

from . import content_policy
from .errors import StudioError

MAX_TEXT = 200
ROUND_SIZE = 4
MORE_SIZE = 2  # "mehr davon": Identity Edit braucht ca. 145 s je Bild
MORE_PROMPT = ("Create a new photograph of this same person with the same face, hair, clothing and build, standing in a slightly different relaxed pose, "
               "same neutral light grey studio background.")
STRENGTH_MIN, STRENGTH_MAX = -6.0, 6.0
FIELDS = [("face", "Gesicht"), ("hair", "Haare"), ("skin", "Haut"), ("build", "Körperbau (Text)"), ("outfit", "Outfit"), ("makeup", "Make-up"),
          ("tattoos", "Tattoos"), ("extra", "Sonstiges")]
TYPES = {"man": "an adult man", "woman": "an adult woman", "person": "an adult person"}


def clean_text(value, what: str) -> str:
    t = " ".join(str(value or "").split())
    if len(t) > MAX_TEXT:
        raise StudioError(f"{what}: hoechstens {MAX_TEXT} Zeichen.")
    if re.search(r"[{}<>\[\]]", t):
        raise StudioError(f"{what}: Klammern sind nicht erlaubt.")
    t = t.strip(" .,")
    check_sfw(t, what)
    return t


def check_sfw(text: str, what: str = "Text") -> None:
    """Der Editor erzeugt nur jugendfreie Erwachsene: sexuelle Begriffe, Badebekleidung/Entkleiden und Hinweise auf Minderjaehrige sind gesperrt."""
    for rx, msg in ((content_policy.NSFW_WORDS, "Erwachsenen-Inhalt ist nicht Teil des Editors."),
                    (content_policy.BODY_TERMS, "Badebekleidung/Unterwaesche/Entkleiden ist nicht Teil des Editors."),
                    (content_policy.MINOR_TERMS, "Der Editor erzeugt nur Erwachsene (ab 18)."),
                    (content_policy.AMBIGUOUS_YOUNG, "Der Editor erzeugt nur Erwachsene (ab 18); bitte 'man' oder 'woman' verwenden.")):
        if rx.search(text or ""):
            raise StudioError(f"{what}: {msg}")


def check_age(value) -> int:
    try:
        age = int(str(value).strip())
    except (TypeError, ValueError):
        raise StudioError("Das Alter muss eine Zahl ab 18 sein.")
    if not 18 <= age <= 120:
        raise StudioError("Der Editor erzeugt nur Erwachsene: Alter von 18 bis 120.")
    return age


def clean_name(value) -> str:
    n = " ".join(str(value or "").split())
    if not n or len(n) > 60 or re.search(r"[{}<>\[\]/\\]", n):
        raise StudioError("Bitte einen Namen angeben (hoechstens 60 Zeichen, ohne Klammern und Schraegstriche).")
    check_sfw(n, "Name")
    return n


def clean_strength(value) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise StudioError("Der Körperbau-Regler braucht eine Zahl.")
    if not STRENGTH_MIN <= v <= STRENGTH_MAX:
        raise StudioError(f"Körperbau-Regler zwischen {STRENGTH_MIN:g} und {STRENGTH_MAX:g}.")
    return round(v, 2)


def build_prompt(kind: str, age: int, fields: dict) -> str:
    who = TYPES.get(kind)
    if not who:
        raise StudioError("Typ: man, woman oder person.")
    parts = [f"{who}, about {age} years old"]
    for k, _ in FIELDS:
        v = fields.get(k, "")
        if v:
            parts.append(v)
    return ("A plain full-body studio photograph of " + ", ".join(parts) + ", standing in a relaxed pose facing the camera, "
            "neutral light grey seamless background, sharp focus, natural skin texture.")


def new_draft(name, age, kind, fields, strength) -> dict:
    d = {"id": uuid.uuid4().hex[:10], "version": 1, "rounds": [], "pick": None, "card_key": None}
    d.update(update_fields({}, name, age, kind, fields, strength))
    return d


def update_fields(d: dict, name, age, kind, fields, strength) -> dict:
    out = dict(d)
    out["name"] = clean_name(name)
    out["age"] = check_age(age)
    if kind not in TYPES:
        raise StudioError("Typ: man, woman oder person.")
    out["kind"] = kind
    out["fields"] = {k: clean_text((fields or {}).get(k, ""), label) for k, label in FIELDS}
    out["strength"] = clean_strength(strength)
    out["prompt"] = build_prompt(kind, out["age"], out["fields"])
    return out


def folder(data_dir: Path) -> Path:
    f = Path(data_dir) / "_charakter"
    f.mkdir(parents=True, exist_ok=True)
    return f


def path_of(data_dir: Path, draft_id: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{10}", str(draft_id)):
        raise StudioError("Unbekannter Entwurf.")
    return folder(data_dir) / f"{draft_id}.json"


def load(data_dir: Path, draft_id: str) -> dict:
    p = path_of(data_dir, draft_id)
    try:
        return json.loads(p.read_text("utf-8"))
    except (OSError, ValueError):
        raise StudioError("Unbekannter Entwurf.")


def save(data_dir: Path, d: dict) -> None:
    p = path_of(data_dir, d["id"])
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False), "utf-8")
    os.replace(tmp, p)


def list_all(data_dir: Path) -> list[dict]:
    out = []
    for p in sorted(folder(data_dir).glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            d = json.loads(p.read_text("utf-8"))
            out.append({"id": d["id"], "name": d["name"], "age": d["age"], "rounds": len(d["rounds"]), "card_key": d.get("card_key"),
                        "thumb": (d.get("pick") or {}).get("path") or next((r["results"][0] for r in reversed(d["rounds"]) if r.get("results")), None)})
        except (OSError, ValueError, KeyError):
            continue
    return out


def card_fields(d: dict) -> dict:
    f = d["fields"]
    appearance = "; ".join(v for k, _ in FIELDS if (v := f.get(k)) and k not in ("outfit",))
    return {"display_name": d["name"], "age": str(d["age"]), "origin": "fictional", "appearance": appearance, "outfit": f.get("outfit", ""),
            "description": f"Erfundene Figur, mit dem Charakter-Editor erstellt ({TYPES[d['kind']]}, ca. {d['age']} Jahre).",
            "notes": f"Prompt: {d['prompt']} Koerperbau-Regler: {d['strength']:g}."}
