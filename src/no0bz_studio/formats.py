"""Ausgabeformate 16:9 und 9:16 (Kantenlaengen durch 16 teilbar, wie von den Modellen verlangt)."""
from .errors import WorkflowError

FORMATS = {
    "16:9": {"standard": (1280, 720), "hd": (1536, 864)},
    "9:16": {"standard": (720, 1280), "hd": (864, 1536)},
    "1:1": {"standard": (1024, 1024), "hd": (1280, 1280)},    # CD, Icons, quadratische Requisiten
    "4:3": {"standard": (1024, 768), "hd": (1280, 960)},      # Requisiten
    "3:4": {"standard": (768, 1024), "hd": (960, 1280)},      # Portraet-/Lipsync-Referenzen
}


def resolve_size(fmt: str, quality: str = "standard") -> tuple[int, int]:
    if fmt not in FORMATS:
        raise WorkflowError(f"Unbekanntes Format '{fmt}'. Erlaubt: {', '.join(FORMATS)}")
    if quality not in FORMATS[fmt]:
        raise WorkflowError(f"Unbekannte Qualitaetsstufe '{quality}'. Erlaubt: {', '.join(FORMATS[fmt])}")
    return FORMATS[fmt][quality]
