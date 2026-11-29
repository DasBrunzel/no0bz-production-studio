"""Referenzrollen, Referenzschutz und Prompt-Aufbau.

Jede Referenz bekommt eine klare Aufgabe (Handover 6.2/6.3). Der Prompt benennt
"image N" mit Rolle und nennt, was erhalten bleiben soll.
"""
from dataclasses import dataclass, field

from .errors import WorkflowError

ROLES = {
    "character": ("the person", ["face", "hairstyle", "head shape", "tattoos", "body build", "skin"]),
    "outfit": ("the clothing", ["cut", "colour", "pattern", "material", "accessories"]),
    "location": ("the location", ["architecture", "room layout", "walls", "floor", "set dressing"]),
    "object": ("the object", ["shape", "colour", "material", "details"]),
    "lighting": ("the lighting mood", ["light direction", "colour temperature", "contrast"]),
    "style": ("the visual style", ["colour grading", "film look", "texture"]),
}


@dataclass
class Reference:
    path: str
    role: str
    name: str = ""
    protect: list[str] = field(default_factory=list)  # leer = Standardliste der Rolle

    def __post_init__(self):
        if self.role not in ROLES:
            raise WorkflowError(f"Unbekannte Referenzrolle '{self.role}'. Erlaubt: {', '.join(ROLES)}")


def build_prompt(scene: str, refs: list[Reference], single_subject: bool = False, label: str = "Image {n}") -> str:
    """Setzt Szene und Referenzrollen zu einem Edit-Prompt zusammen."""
    if not scene.strip():
        raise WorkflowError("Die Szenenbeschreibung ist leer.")
    parts = []
    for i, r in enumerate(refs, 1):
        label_, default = ROLES[r.role]
        ref_label = label
        keep = ", ".join(r.protect or default)
        who = f" ({r.name})" if r.name else ""
        parts.append(f"{ref_label.format(n=i)} shows {label_}{who}: keep its {keep} identical.")
    text = " ".join(parts + [scene.strip()])
    if single_subject:
        text += " Only the referenced subjects appear in the picture, no other people."
    return text


# Realismus-Modus: Texte, die den typischen "AI-/Foto-Filter-Look" vermeiden (Test 2026-11-29).
REALISM_SUFFIX = ("Unedited candid smartphone snapshot, natural flat lighting, no filter, no HDR, "
                  "no color grading, visible skin pores and imperfections, ordinary uncinematic framing.")

FILTER_WORDS = ["cinematic", "dramatic", "epic", "stunning", "masterpiece", "ultra detailed", "8k", "hdr",
                "golden hour", "glowing", "vibrant", "moody", "volumetric", "bokeh", "teal and orange"]


def filter_words(text: str) -> list[str]:
    """Woerter im Prompt, die erfahrungsgemaess den AI-Look verstaerken."""
    low = text.lower()
    return [w for w in FILTER_WORDS if w in low]
