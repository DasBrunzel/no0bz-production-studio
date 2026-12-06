"""Prompt-Assistent: Deutsch -> Englisch, Bildverweise pro Engine, Regeln aus den Modelltests, optional LLM (Ollama).

Alles hier liefert nur einen Vorschlag; der Benutzer sieht ihn und uebernimmt ihn bewusst.
Wissensbasis: docs/knowledge/prompt_guides.md (Quellen dort).
"""
import re

from .roles import FILTER_WORDS

LABEL = {"qwen": "image {n}", "flux2": "image {n}", "flux2_9b": "image {n}", "h3image": "Picture {n}"}
SHOT_WORDS = ["close-up", "closeup", "wide shot", "full body", "medium shot", "totale", "nahaufnahme", "halbtotale"]
INSTRUMENTS = ["bass", "guitar", "gitarre", "drum", "schlagzeug", "microphone", "mikrofon", "keyboard", "banjo", "violin"]

ENGINE_GUIDES = {
    "qwen": ("Qwen-Image-Edit-2511: beschreibe wie einen Arbeitsauftrag, was sich aendert UND was gleich bleibt. "
             "Bilder als 'image 1/2/3' benennen (max. 3 Referenzen), jeder Referenz eine Rolle geben. "
             "Handlungen ausdruecklich zuordnen und das Gegenteil ausschliessen. Einstellungsgroesse folgt dem Prompt kaum: Kamera-LoRA nutzen. "
             "Bei stilisierten Figuren keinen Foto-Realismus-Text."),
    "flux2": ("FLUX.2 Klein: fliessende Saetze statt Stichwortlisten, Wichtiges zuerst (Motiv, Handlung, Stil, Umgebung, Details). "
              "Keine Prompt-Aufwertung im Modell, der Prompt ist das Ergebnis. Bilder als 'image N' mit Rolle nennen (max. 4); "
              "beschreibe, was sich aendert und wie die Elemente kombiniert werden, nicht was die Referenzen zeigen."),
    "h3image": ("MiniMax H3 Image: Bilder als <Picture N> benennen. Szene, Figuren und Ort in klaren, ausfuehrlichen Saetzen, "
                "Rollen der Referenzen nennen, Handlungen je Figur zuordnen. Mit 8 GB hoechstens 4 Referenzen."),
}
ENGINE_GUIDES["flux2_9b"] = ENGINE_GUIDES["flux2"]

SYSTEM_PROMPT = (
    "You write image-generation prompts for a reference-based image editor. Output ONLY the final English prompt, no preface, "
    "no quotes, max 120 words. Keep every image reference (image N / Picture N) and every statement about who does what. "
    "Do not invent new people, objects or text. Avoid filter words (cinematic, dramatic, epic, golden hour, 8k, HDR, bokeh, glowing, moody). "
    "Prefer plain, concrete, photographic or matching-style language. Model guide: {guide}")

_DE_HINTS = re.compile(r"[äöüß]|\b(und|der|die|das|ein|eine|mit|auf|im|in einer|steht|sitzt|hält|haelt|nicht|kein|keine|bild)\b", re.I)


def looks_german(text: str) -> bool:
    return len(_DE_HINTS.findall(text)) >= 2 or bool(re.search(r"[äöüß]", text))


def fix_translation(src: str, out: str) -> str:
    """Kleine Korrekturen typischer Uebersetzungsfehler fuer Bildprompts."""
    low = src.lower()
    if "puppe" in low or "marionette" in low:
        out = re.sub(r"\bdolls?\b", lambda m: "puppets" if m.group(0).lower().endswith("s") else "puppet", out, flags=re.I)
    if "schlagzeug" in low:
        out = re.sub(r"\bdrums?\b", "drum kit", out, flags=re.I)
    return out


def normalize_labels(text: str, engine: str) -> str:
    fmt = LABEL.get(engine, "image {n}")
    return re.sub(r"\b(?:picture|image|bild)\s+(\d)\b", lambda m: fmt.format(n=m.group(1)), text, flags=re.I)


def rule_notes(scene: str, engine: str, refs: list[dict], realism: bool) -> tuple[list[str], list[str]]:
    """(Hinweise, Aenderungen). Aenderungen sind bereits im bereinigten Text enthalten."""
    notes, changes = [], []
    low = scene.lower()
    persons = [r for r in refs if r.get("role") == "character"]
    if len(persons) >= 2 and any(w in low for w in INSTRUMENTS) and not re.search(r"\b(no|not|without)\b", low):
        notes.append("Mehrere Figuren und ein Instrument: ordne die Handlung ausdruecklich zu und schliesse das Gegenteil aus, "
                     "z. B. 'the person in image 1 plays the bass and has NO microphone'.")
    if any(r.get("role") == "location" for r in refs) and persons:
        notes.append("Ortsreferenz zusammen mit Personen: Personen und Gegenstaende der Ortsreferenz werden mitgenommen; "
                     "besser eine Ortsreferenz ohne Personen und Ortsmerkmale im Text nennen.")
    if any(w in low for w in SHOT_WORDS) and engine == "qwen":
        notes.append("Einstellungsgroesse (Totale/Nahaufnahme) befolgt Qwen im Prompt kaum: Workflow qwen.camera_angle (Kamera-LoRA) nutzen.")
    if len(persons) >= 3 and engine == "qwen":
        notes.append("Ab 3 Figuren vermischt Qwen Merkmale: Klein 9B oder MiniMax H3 verwenden.")
    if engine in ("flux2", "flux2_9b") and len(refs) > 4:
        notes.append("FLUX.2 Klein unterstuetzt hoechstens 4 Referenzen.")
    if realism and engine == "qwen" and any(r.get("role") == "style" for r in refs):
        notes.append("Realismus-Text und Stilreferenz widersprechen sich evtl.")
    return notes, changes


def strip_filter_words(text: str) -> tuple[str, list[str]]:
    removed = []
    for w in FILTER_WORDS:
        pat = re.compile(r"\b" + re.escape(w) + r"\b[,]?\s*", re.I)
        if pat.search(text):
            removed.append(w)
            text = pat.sub("", text)
    return re.sub(r"\s{2,}", " ", text).strip(), removed


ASSIST_VERSION = 1   # erhoehen, wenn sich Regeln/Systemtext aendern (steht im Protokoll)


def protocol_note(pa, scene: str) -> dict | None:
    """Vermerk fuers Protokoll (`meta["prompt_assist"]`): nur, wenn der uebernommene Vorschlag unveraendert im Szenenfeld steht (sonst waere er falsch)."""
    if not isinstance(pa, dict) or str(pa.get("text", "")).strip() != scene.strip():
        return None
    out = {k: pa.get(k) for k in ("kind", "provider", "translator", "llm_model", "version") if isinstance(pa.get(k), (str, int, type(None)))}
    out["original"] = str(pa.get("original", ""))[:4000]
    return out


def assist(scene: str, engine: str, refs: list[dict], realism: bool, translate=None, llm=None) -> dict:
    """translate(text)->text (Deutsch->Englisch) und llm(system, user)->text sind optional."""
    out = {"original": scene, "translated": None, "improved": None, "notes": [], "changes": [], "provider": "rules", "version": ASSIST_VERSION}
    text = scene.strip()
    if translate and looks_german(text):
        try:
            text = fix_translation(scene, translate(text))
            out["translated"] = text
            out["changes"].append("Aus dem Deutschen ins Englische uebersetzt.")
        except Exception as e:  # Uebersetzer fehlt/Fehler: weiter mit Originaltext
            out["notes"].append(f"Uebersetzung nicht moeglich: {e}")
    elif looks_german(text):
        out["notes"].append("Der Text scheint deutsch zu sein; die Modelle verstehen Englisch besser (Uebersetzer einrichten).")
    norm = normalize_labels(text, engine)
    if norm != text:
        out["changes"].append("Bildverweise an die Engine angepasst (" + LABEL.get(engine, "image {n}").format(n="N") + ").")
        text = norm
    text, removed = strip_filter_words(text)
    if removed:
        out["changes"].append("Filter-Woerter entfernt: " + ", ".join(removed) + ".")
    notes, changes = rule_notes(text, engine, refs, realism)
    out["notes"] += notes
    out["improved"] = text
    if llm:
        roles = "; ".join(f"{LABEL.get(engine, 'image {n}').format(n=i)} = {r.get('role')}" + (f" ({r['name']})" if r.get("name") else "")
                          for i, r in enumerate(refs, 1)) or "no reference images"
        try:
            res = llm(SYSTEM_PROMPT.format(guide=ENGINE_GUIDES.get(engine, ENGINE_GUIDES["flux2"])),
                      f"Reference roles: {roles}\nScene description:\n{text}")
            res = res.strip().strip('"')
            if 10 < len(res) <= 1500:
                out["improved"], out["provider"] = res, "llm"
                out["changes"].append("Mit dem lokalen Sprachmodell (Ollama) umformuliert.")
            else:
                out["notes"].append("Das Sprachmodell lieferte keinen brauchbaren Text; Regel-Ergebnis wird gezeigt.")
        except Exception as e:
            out["notes"].append(f"Sprachmodell nicht verfuegbar: {e}")
    return out
