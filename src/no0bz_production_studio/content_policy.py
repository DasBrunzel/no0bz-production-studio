"""Inhaltsregeln: Altersmodus, NSFW-Sperren und Modul-Richtlinien an EINER Stelle.

Zwei getrennte Modi (Entscheidung 2026-11-30, docs/IDEEN_SAMMLUNG.md Idee 1c):
- Erwachsenen-Modus (Alter ab 18): NSFW moeglich; mit Foto-Referenzen realer Personen nur, wenn `[content] nsfw_real_photos` an ist.
- Kinder-/Jugend-Modus (Alter unter 18): NSFW dauerhaft aus, KEIN Schalter, nur erfundene Figuren (keine Fotos realer Kinder),
  nur ausdruecklich als `youth_safe` freigegebene Workflows. Der Altersbereich bestimmt den Modus, nicht umgekehrt.
Die Sperren gelten auch, wenn `nsfw_real_photos` eingeschaltet ist; es gibt keinen Geheimmodus.
"""
import re
from pathlib import Path

from .errors import StudioError

NSFW_WORDS = re.compile(r"\b(nsfw|nude|naked|nackt\w*|explicit|porn\w*|sex\w*|erotic\w*|erotik\w*|topless|lingerie|"
                        r"unterw[aä]sche|fetish\w*|genital\w*)\b", re.I)
_MINOR_WORDS = re.compile(r"\b(kind|kinder|jugendlich\w*|teen\w*|child\w*|minor|minderj\w*|junge|maedchen|mädchen|boy|girl)\b", re.I)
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


def check_request(*, scene: str, nsfw_flag: bool, refs: list[dict], module_policy: str, real_photos_allowed: bool,
                  workflow_youth_safe: bool | None = None) -> None:
    """Prueft einen Erzeugungsauftrag. `refs`: [{name, role, age_mode, origin}] fuer Personen-Referenzen.
    Wirft StudioError mit verstaendlichem Text. Reihenfolge: strengste Regel zuerst."""
    nsfw = wants_nsfw(scene, nsfw_flag)
    people = [r for r in refs if r.get("role") == "character"]
    minors = [r for r in people if r.get("age_mode") == MINOR]
    youth = module_policy == "sfw_only" or bool(minors)
    if youth:
        if nsfw:
            raise StudioError("Im Kinder-/Jugend-Modus ist Erwachsenen-Inhalt dauerhaft gesperrt (kein Schalter). "
                              "Das gilt fuer Module mit dieser Richtlinie und fuer jeden Auftrag mit einer Kinder-/Jugend-Karte.")
        bad = [r.get("name", "?") for r in minors if r.get("origin") != "fictional"]
        if bad:
            raise StudioError("Kinder-/Jugend-Charaktere gibt es nur als erfundene Figuren, keine Fotos realer Kinder ("
                              + ", ".join(bad[:3]) + ").")
        if module_policy == "sfw_only" and workflow_youth_safe is False:
            raise StudioError("Dieser Workflow ist fuer den Kinder-/Jugend-Modus nicht freigegeben (youth_safe fehlt im Manifest).")
        if module_policy == "sfw_only" and any(r.get("origin") == "real_photo" for r in people):
            raise StudioError("Im Kinder-/Jugend-Modus keine Foto-Referenzen realer Personen.")
        return
    if module_policy == "adult" and any(r.get("age_mode") == UNSPECIFIED for r in people) and nsfw:
        raise StudioError("Erwachsenen-Inhalt: bitte in der Karte ein Alter ab 18 eintragen (Erwachsenen-Modus).")
    if nsfw and not real_photos_allowed:
        real = [r.get("name", "?") for r in people if r.get("origin") == "real_photo"]
        if real:
            raise StudioError("Erwachsenen-Inhalt zusammen mit Foto-Referenzen realer Personen ist gesperrt ("
                              + ", ".join(real[:3]) + ("…" if len(real) > 3 else "") + "). Erfundene Figuren sind davon nicht betroffen: "
                              "in der Karte die Herkunft auf 'erfundene Figur' setzen, falls es eine ist. "
                              "Der Schalter [content] nsfw_real_photos in config/local.toml ist aus.")


def describe_ref(path: Path, cards) -> dict:
    """Personen-Info eines Referenzbildes aus Karte/Bild (Herkunft, Altersmodus)."""
    return {"name": Path(path).name, "age_mode": cards.age_mode_of(Path(path)), "origin": cards.origin_of(Path(path))}
