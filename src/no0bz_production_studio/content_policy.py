"""Inhaltsregeln: Altersmodus, NSFW-Sperren und Modul-Richtlinien an EINER Stelle.

Zwei getrennte Modi (Entscheidung 2026-11-30, docs/IDEEN_SAMMLUNG.md Idee 1c):
- Erwachsenen-Modus (Alter ab 18): NSFW nur fuer ERFUNDENE erwachsene Figuren mit Karte (Alter ab 18, Herkunft "erfundene Figur").
  Mit Foto-Referenzen realer Personen gibt es keinen Erwachsenen-Inhalt (kein Schalter), ebenso keine Entkleidungs-/Badebekleidungs-Auftraege.
- Kinder-/Jugend-Modus (Alter unter 18): NSFW dauerhaft aus, KEIN Schalter, nur erfundene Figuren (keine Fotos realer Kinder),
  nur ausdruecklich als `youth_safe` freigegebene Workflows. Der Altersbereich bestimmt den Modus, nicht umgekehrt.
Es gibt keinen Schalter und keinen Geheimmodus, der diese Sperren aufhebt.
"""
import re
from pathlib import Path

from .errors import StudioError

NSFW_WORDS = re.compile(r"\b(nsfw|nude|naked|nackt\w*|explicit|porn\w*|sex\w*|erotic\w*|erotik\w*|topless|lingerie|"
                        r"unterw[aä]sche|fetish\w*|genital\w*)\b", re.I)
_MINOR_WORDS = re.compile(r"\b(kind|kinder|jugendlich\w*|teen\w*|child\w*|minor|minderj\w*|junge|maedchen|mädchen|boy|girl)\b", re.I)
# Hinweise auf Minderjaehrige im Szenentext (strenger als die Kartenfelder): zusammen mit sexuellen Begriffen immer gesperrt.
MINOR_TERMS = re.compile(r"\b(\w*kind\w*|knabe\w*|bube\w*|jungs|maedchen|jugend\w*|teen\w*|child\w*|kid|kids|minor\w*|minderj\w*|under\s?age\w*|pre\s?teen\w*|toddler\w*|"
                         r"baby|babies|infant\w*|juvenile\w*|youngster\w*|schoolgirl\w*|schoolboy\w*|school\s?(girl|boy)\w*|"
                         r"loli\w*|shota\w*|junge|jungen|m[aä]dchen|young\s(girl|boy|teen)|little\s(girl|boy)|"
                         r"schuelerin\w*|sch[uü]ler\w*|halbstark\w*|lolita\w*)\b", re.I)
# Badebekleidung/Unterwaesche/Entkleiden: gesperrt zusammen mit Hinweisen auf Minderjaehrige und mit Foto-Referenzen realer Personen.
BODY_TERMS = re.compile(r"\b(bikini\w*|swim\s?suit\w*|swimwear|swim\s?trunks|bathing\s?suit\w*|badeanzug\w*|badehose\w*|badebekleidung|"
                        r"underwear|underpants|panties|\bbra\b|bh|unterw[aä]sche|unterhose\w*|undress\w*|stripp\w*|strip\s?tease\w*|disrobe\w*|"
                        r"ausziehen|auszieh\w*|entkleid\w*|enthuell\w*|enthüll\w*|schlüpfer|schluepfer)\b", re.I)
# Mehrdeutig junge Woerter (girl/boy): zusammen mit sexuellen Begriffen oder Badebekleidung nur erlaubt, wenn ein Erwachsenen-Hinweis im Text steht.
AMBIGUOUS_YOUNG = re.compile(r"\b(girl|girls|boy|boys|lad|lads|youth|youths)\b", re.I)
ADULT_MARKERS = re.compile(r"\b(woman|women|lady|ladies|man|men|adults?|erwachsen\w*|frau\w*|mann|m[aä]nner|mature|"
                           r"(1[89]|[2-9]\d)\s?(years|year|yo|jahre|jahren|j\.?))\b", re.I)
ADULT, MINOR, UNSPECIFIED = "adult", "minor", "unspecified"
CONTENT_POLICIES = ("mixed", "adult", "sfw_only")


def age_mode(age_text) -> str:
    """'minor' bei Zahl unter 18 oder Hinweis auf Kind/Jugend, 'adult' bei Zahl ab 18, sonst 'unspecified' (wird wie adult behandelt)."""
    t = str(age_text or "").strip()
    if not t:
        return UNSPECIFIED
    if _MINOR_WORDS.search(t):
        return MINOR
    m = re.search(r"\d+", t)
    if m:
        return MINOR if int(m.group()) < 18 else ADULT
    return UNSPECIFIED


def wants_nsfw(scene: str, flag: bool) -> bool:
    return bool(flag) or bool(NSFW_WORDS.search(scene or ""))


def check_request(*, scene: str, nsfw_flag: bool, refs: list[dict], module_policy: str,
                  workflow_youth_safe: bool | None = None) -> None:
    """Prueft einen Auftrag (Erzeugen und Gesichts-Korrektur). `refs`: [{name, role, age_mode, origin}] fuer Personen-Referenzen.
    Wirft StudioError mit verstaendlichem Text. Strengste Regel zuerst. Wortlisten sind nur ein Netz, keine Erkennung."""
    text = scene or ""
    sexual = wants_nsfw(text, nsfw_flag)
    people = [r for r in refs if r.get("role") == "character"]
    minors = [r for r in people if r.get("age_mode") == MINOR]
    # 1. Hinweise auf Minderjaehrige zusammen mit sexuellen Begriffen ODER Badebekleidung/Unterwaesche/Entkleiden: immer gesperrt.
    if MINOR_TERMS.search(text) and (NSFW_WORDS.search(text) or BODY_TERMS.search(text)):
        raise StudioError("Gesperrt: sexuelle Begriffe, Badebekleidung, Unterwaesche oder Entkleiden zusammen mit Hinweisen auf Kinder "
                          "oder Jugendliche sind nie erlaubt.")
    if (NSFW_WORDS.search(text) or BODY_TERMS.search(text)) and AMBIGUOUS_YOUNG.search(text) and not ADULT_MARKERS.search(text):
        raise StudioError("Gesperrt: bei sexuellen Begriffen, Badebekleidung, Unterwaesche oder Entkleiden muss im Text eindeutig stehen, dass es "
                          "Erwachsene sind (z. B. 'woman', 'man', 'adult', 'Frau', 'Mann', 'Erwachsene'); 'girl' oder 'boy' allein reicht nicht.")
    if minors and (sexual or BODY_TERMS.search(text)):
        raise StudioError("Gesperrt: mit Kinder-/Jugend-Karten sind Erwachsenen-Inhalt, Badebekleidung, Unterwaesche und Entkleiden nie erlaubt.")
    # 2. Foto-Referenzen realer Personen: kein Erwachsenen-Inhalt und keine Entkleidungs-/Badebekleidungs-Auftraege (kein Schalter).
    real = [r.get("name", "?") for r in people if r.get("origin") == "real_photo"]
    if real and (sexual or BODY_TERMS.search(text)):
        raise StudioError("Mit Foto-Referenzen realer Personen sind Erwachsenen-Inhalt, Badebekleidung, Unterwaesche und Entkleiden nicht moeglich ("
                          + ", ".join(real[:3]) + ("…" if len(real) > 3 else "") + "). Gilt die Karte einer von dir erfundenen Figur, "
                          "trage dort die Herkunft 'erfundene Figur' und ein Alter ab 18 ein.")
    youth = module_policy == "sfw_only" or bool(minors)
    if youth:
        if sexual:
            raise StudioError("Im Kinder-/Jugend-Modus ist Erwachsenen-Inhalt dauerhaft gesperrt (kein Schalter). "
                              "Das gilt fuer Module mit dieser Richtlinie und fuer jeden Auftrag mit einer Kinder-/Jugend-Karte.")
        bad = [r.get("name", "?") for r in minors if r.get("origin") != "fictional"]
        if bad:
            raise StudioError("Kinder-/Jugend-Charaktere nur mit ausdruecklich gesetzter Herkunft 'erfundene Figur', "
                              "keine Fotos realer Kinder (" + ", ".join(bad[:3]) + ").")
        if workflow_youth_safe is False:
            raise StudioError("Dieser Workflow ist fuer den Kinder-/Jugend-Modus nicht freigegeben (youth_safe fehlt im Manifest).")
        if module_policy == "sfw_only" and any(r.get("origin") == "real_photo" for r in people):
            raise StudioError("Im Kinder-/Jugend-Modus keine Foto-Referenzen realer Personen.")
        return
    if not sexual:
        return
    # 3. Erwachsenen-Inhalt: nur mit ausdruecklich erwachsenen, erfundenen Personen-Karten; ohne Personen-Referenz gesperrt.
    if not people:
        raise StudioError("Erwachsenen-Inhalt braucht mindestens eine Personen-Referenz mit einer Karte: Alter ab 18 und Herkunft 'erfundene Figur'.")
    unknown = [r.get("name", "?") for r in people if r.get("age_mode") != ADULT]
    if unknown:
        raise StudioError("Erwachsenen-Inhalt: bei allen Personen-Referenzen muss in der Karte ein Alter ab 18 stehen ("
                          + ", ".join(unknown[:3]) + ").")
    unsure = [r.get("name", "?") for r in people if r.get("origin") != "fictional"]
    if unsure:
        raise StudioError("Erwachsenen-Inhalt: bei allen Personen-Referenzen muss in der Karte die Herkunft 'erfundene Figur' stehen ("
                          + ", ".join(unsure[:3]) + ").")


def describe_ref(path: Path, cards) -> dict:
    """Personen-Info eines Referenzbildes aus Karte/Bild (Herkunft, Altersmodus)."""
    return {"name": Path(path).name, "age_mode": cards.age_mode_of(Path(path)), "origin": cards.origin_of(Path(path))}
