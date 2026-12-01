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

# Kinder-/Jugend-Modus (Idee 1c): nur erfundene Figuren, nur Illustrationsstil (Bilderbuch), immer vollstaendig bekleidet, wenige Textbausteine,
# kein Koerper-Regler, keine Make-up-/Tattoo-Felder. Strenger als der Erwachsenen-Modus; zusaetzlich sperrt `youth_safe` im Manifest alle anderen Workflows.
YOUTH_MIN_AGE, YOUTH_MAX_AGE = 4, 17
YOUTH_MAX_TEXT = 100
YOUTH_FIELDS = [("face", "Gesicht"), ("hair", "Haare"), ("skin", "Haut"), ("outfit", "Kleidung"), ("extra", "Sonstiges (z. B. Brille, Rucksack)")]
YOUTH_TYPES = {"boy": "a boy", "girl": "a girl", "child": "a child"}
YOUTH_WORKFLOWS = {"illustration": "krea2.youth_t2i.0", "photo": "krea2.youth_photo_t2i.0"}  # beide youth_safe: keine LoRA-Wahl, keine Referenzbilder
YOUTH_STYLES = {"illustration": "Bilderbuch-Illustration (Aquarell)", "photo": "Foto-Stil"}
YOUTH_BLOCK = re.compile(
    r"(?i)\b(photo|photograph|photographic|photorealistic|realistic|real|skin[- ]?tight|tight|revealing|bare|barefoot|shirtless|topless|bottomless|crop[- ]?top|"
    r"mini[- ]?skirt|short shorts|cleavage|chest|breast|bust|hips?|thighs?|belly|stomach|navel|buttocks?|butt|legs? apart|spread|lying|bed|bath|bathroom|shower|wet|"
    r"sleep(?:ing|wear)?|pajamas?|nightgown|diaper|hot|sexy|cute body|seductive|provocative|pose[sd]? (?:sexy|seductively)|"
    r"nackt|oben ohne|barfuss|barfuß|freizuegig|freizügig|eng anliegend|dusche|badewanne|bett)\b")


MORE_PROMPT_YOUTH = {
    "illustration": ("Create a new picture of this same child with the same face, hair, clothing and build, in exactly the same watercolor picture-book illustration style, "
                     "standing in a slightly different relaxed pose, same plain off-white background."),
    "photo": ("Create a new photograph of this same child with the same face, hair, clothing and build, standing in a slightly different relaxed pose, "
              "same plain light grey studio background, fully dressed in everyday clothes."),
}


def more_prompt(d: dict) -> str:
    """Anweisung fuer 'Mehr davon' (Identity Edit); im Jugend-Modus je nach Stil, kindgerecht und vollstaendig bekleidet."""
    if d.get("mode") == "youth":
        return MORE_PROMPT_YOUTH[d.get("style", "illustration")]
    return MORE_PROMPT


def clean_text(value, what: str, youth: bool = False) -> str:
    t = " ".join(str(value or "").split())
    limit = YOUTH_MAX_TEXT if youth else MAX_TEXT
    if len(t) > limit:
        raise StudioError(f"{what}: hoechstens {limit} Zeichen.")
    if re.search(r"[{}<>\[\]]", t):
        raise StudioError(f"{what}: Klammern sind nicht erlaubt.")
    t = t.strip(" .,")
    if youth:
        check_youth(t, what)
    else:
        check_sfw(t, what)
    return t


def check_youth(text: str, what: str = "Text") -> None:
    """Kinder-/Jugend-Modus: sexuelle Begriffe, Badebekleidung/Entkleiden (Wortlisten der Inhaltsregeln) plus Koerper-, Foto- und Schlafzimmer-Begriffe gesperrt."""
    for rx, msg in ((content_policy.NSFW_WORDS, "Erwachsenen-Inhalt ist im Kinder-/Jugend-Modus dauerhaft gesperrt."),
                    (content_policy.BODY_TERMS, "Badebekleidung/Unterwaesche/Entkleiden ist gesperrt."),
                    (YOUTH_BLOCK, "Dieser Begriff ist im Kinder-/Jugend-Modus nicht erlaubt (nur alltaegliche, vollstaendige Kleidung, Illustrationsstil).")):
        if rx.search(text or ""):
            raise StudioError(f"{what}: {msg}")


def check_sfw(text: str, what: str = "Text") -> None:
    """Der Editor erzeugt nur jugendfreie Erwachsene: sexuelle Begriffe, Badebekleidung/Entkleiden und Hinweise auf Minderjaehrige sind gesperrt."""
    for rx, msg in ((content_policy.NSFW_WORDS, "Erwachsenen-Inhalt ist nicht Teil des Editors."),
                    (content_policy.BODY_TERMS, "Badebekleidung/Unterwaesche/Entkleiden ist nicht Teil des Editors."),
                    (content_policy.MINOR_TERMS, "Der Editor erzeugt nur Erwachsene (ab 18)."),
                    (content_policy.AMBIGUOUS_YOUNG, "Der Editor erzeugt nur Erwachsene (ab 18); bitte 'man' oder 'woman' verwenden.")):
        if rx.search(text or ""):
            raise StudioError(f"{what}: {msg}")


def check_age(value, youth: bool = False) -> int:
    try:
        age = int(str(value).strip())
    except (TypeError, ValueError):
        raise StudioError("Das Alter muss eine Zahl sein." if youth else "Das Alter muss eine Zahl ab 18 sein.")
    if youth:
        if not YOUTH_MIN_AGE <= age <= YOUTH_MAX_AGE:
            raise StudioError(f"Kinder-/Jugend-Figuren: Alter von {YOUTH_MIN_AGE} bis {YOUTH_MAX_AGE}.")
        return age
    if not 18 <= age <= 120:
        raise StudioError("Der Editor erzeugt nur Erwachsene: Alter von 18 bis 120.")
    return age


def clean_name(value, youth: bool = False) -> str:
    n = " ".join(str(value or "").split())
    if not n or len(n) > 60 or re.search(r"[{}<>\[\]/\\]", n):
        raise StudioError("Bitte einen Namen angeben (hoechstens 60 Zeichen, ohne Klammern und Schraegstriche).")
    check_youth(n, "Name") if youth else check_sfw(n, "Name")
    return n


def clean_strength(value) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise StudioError("Der Körperbau-Regler braucht eine Zahl.")
    if not STRENGTH_MIN <= v <= STRENGTH_MAX:
        raise StudioError(f"Körperbau-Regler zwischen {STRENGTH_MIN:g} und {STRENGTH_MAX:g}.")
    return round(v, 2)


def build_prompt(kind: str, age: int, fields: dict, youth: bool = False, style: str = "illustration") -> str:
    if youth:
        who = YOUTH_TYPES.get(kind)
        if not who:
            raise StudioError("Typ: boy, girl oder child.")
        parts = [f"{who}, about {age} years old"] + [v for k, _ in YOUTH_FIELDS if (v := fields.get(k, ""))]
        if style == "photo":
            return ("A natural, wholesome documentary-style photograph of " + ", ".join(parts) + ", fully dressed in everyday clothes, "
                    "standing in a relaxed pose facing the camera, full body, plain light grey background, soft daylight.")
        return ("A soft watercolor children's picture-book illustration of " + ", ".join(parts) + ", fully dressed in everyday clothes, "
                "standing in a relaxed pose facing the viewer, full body, plain off-white background, gentle friendly style.")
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


def new_draft(name, age, kind, fields, strength, mode: str = "adult", style: str = "illustration") -> dict:
    if mode not in ("adult", "youth"):
        raise StudioError("Unbekannter Modus.")
    if style not in YOUTH_STYLES:
        raise StudioError("Unbekannter Stil.")
    d = {"id": uuid.uuid4().hex[:10], "version": 1, "mode": mode, "style": style if mode == "youth" else "photo", "rounds": [], "pick": None, "card_key": None}
    d.update(update_fields(d, name, age, kind, fields, strength))
    return d


def update_fields(d: dict, name, age, kind, fields, strength) -> dict:
    out = dict(d)
    youth = d.get("mode") == "youth"
    out["name"] = clean_name(name, youth)
    out["age"] = check_age(age, youth)
    if kind not in (YOUTH_TYPES if youth else TYPES):
        raise StudioError("Typ: boy, girl oder child." if youth else "Typ: man, woman oder person.")
    out["kind"] = kind
    out["fields"] = {k: clean_text((fields or {}).get(k, ""), label, youth) for k, label in (YOUTH_FIELDS if youth else FIELDS)}
    out["strength"] = 0.0 if youth else clean_strength(strength)  # kein Koerper-Regler im Jugend-Modus
    out["prompt"] = build_prompt(kind, out["age"], out["fields"], youth, d.get("style", "illustration"))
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
            out.append({"id": d["id"], "name": d["name"], "age": d["age"], "rounds": len(d["rounds"]), "card_key": d.get("card_key"), "mode": d.get("mode", "adult"),
                        "thumb": (d.get("pick") or {}).get("path") or next((r["results"][0] for r in reversed(d["rounds"]) if r.get("results")), None)})
        except (OSError, ValueError, KeyError):
            continue
    return out


def card_fields(d: dict) -> dict:
    f = d["fields"]
    youth = d.get("mode") == "youth"
    appearance = "; ".join(v for k, _ in (YOUTH_FIELDS if youth else FIELDS) if (v := f.get(k)) and k not in ("outfit",))
    who = (YOUTH_TYPES if youth else TYPES)[d["kind"]]
    notes = f"Prompt: {d['prompt']}" + ("" if youth else f" Koerperbau-Regler: {d['strength']:g}.")
    return {"display_name": d["name"], "age": str(d["age"]), "origin": "fictional", "appearance": appearance, "outfit": f.get("outfit", ""),
            "description": f"Erfundene Figur ({'Foto-Stil' if d.get('style') == 'photo' else 'Illustration'}), mit dem Charakter-Editor erstellt ({who}, ca. {d['age']} Jahre).", "notes": notes}
