"""LoRA-Katalog (`workflows/lora_catalog.json`): eine Quelle fuer Basis, Trigger, Staerke, Lizenz, Hash und Teststatus.

Der Katalog wird nur gelesen. Dateien ohne Eintrag gelten als "unbekannt, nicht freigegeben". Hashes stehen im Katalog
(einmalig mit `scripts/lora_catalog_tool.py` berechnet) und werden zur Laufzeit nicht neu gerechnet.
"""
from __future__ import annotations

import json
import struct
from dataclasses import dataclass, field
from pathlib import Path

from .errors import WorkflowError

MAX_USER_LORAS = 3          # hoechstens 3 frei gewaehlte LoRAs je Auftrag (8-GB-VRAM)
STRENGTH_SUM_WARN = 2.0     # Summe der Staerken: nur Warnung
TEST_STATES = ("getestet", "ungetestet", "nicht_geeignet")
# neutral = frei waehlbar; person/general = nur feste Workflows; adult = Erwachsenen-LoRA, nur mit Haken NSFW
# (der Haken ist laut content_policy nur mit erfundenen erwachsenen Personen-Karten moeglich, docs/CONTENT_POLICY.md)
CONTENTS = ("neutral", "person", "general", "adult")
BASES = ("qwen_image_edit_2511", "qwen_image_2", "flux2_klein_4b", "flux2_klein_9b", "krea2", "h3_image", "h3_video", "ltx23", "wan22", "sdxl_illustrious")


def norm(name: str) -> str:
    """Katalogschluessel: Pfad relativ zu loras/ mit Schraegstrichen."""
    return str(name).replace("\\", "/").lstrip("/")


@dataclass(frozen=True)
class LoraEntry:
    file: str
    base: str
    base_quant: str = ""
    type: str = ""
    trigger: str = ""
    strength: dict = field(default_factory=lambda: {"default": 1.0, "min": 0.0, "max": 1.0, "tested": None})
    license: str = ""
    commercial: bool | None = None      # None = unbekannt (zaehlt als nicht kommerziell nutzbar)
    source: str = ""
    sha256: str | None = None
    conflicts: tuple = ()
    notes: str = ""
    test_status: str = "ungetestet"
    test_date: str | None = None
    content: str = "neutral"            # siehe CONTENTS
    selectable: bool = False            # frei waehlbar im LORAS-Slot
    needs: tuple = ()                   # Voraussetzungen (z. B. pose_map)

    def public(self) -> dict:
        """Fuer die Oberflaeche (ohne interne Felder)."""
        return {"file": self.file, "base": self.base, "type": self.type, "trigger": self.trigger, "strength": self.strength,
                "license": self.license, "commercial": self.commercial, "conflicts": list(self.conflicts), "notes": self.notes,
                "test_status": self.test_status, "test_date": self.test_date, "content": self.content, "needs": list(self.needs)}


def _entry(d: dict) -> LoraEntry:
    if d.get("test_status", "ungetestet") not in TEST_STATES:
        raise WorkflowError(f"LoRA-Katalog: ungueltiger test_status bei {d.get('file')}.")
    if d.get("base") not in BASES:
        raise WorkflowError(f"LoRA-Katalog: unbekannte Basis '{d.get('base')}' bei {d.get('file')}.")
    if d.get("content", "neutral") not in CONTENTS:
        raise WorkflowError(f"LoRA-Katalog: ungueltiger content bei {d.get('file')}.")
    com = d.get("commercial")
    if com not in (True, False, None):
        raise WorkflowError(f"LoRA-Katalog: commercial muss true, false oder null sein ({d.get('file')}).")
    s = {"default": 1.0, "min": 0.0, "max": 1.0, "tested": None, **(d.get("strength") or {})}
    return LoraEntry(
        file=norm(d["file"]), base=d["base"], base_quant=d.get("base_quant", ""), type=d.get("type", ""),
        trigger=d.get("trigger", ""), strength=s, license=d.get("license", ""), commercial=com,
        source=d.get("source", ""), sha256=d.get("sha256") or None, conflicts=tuple(d.get("conflicts", [])),
        notes=d.get("notes", ""), test_status=d.get("test_status", "ungetestet"), test_date=d.get("test_date"),
        content=d.get("content", "neutral"), selectable=bool(d.get("selectable", False)), needs=tuple(d.get("needs", [])))


class LoraCatalog:
    def __init__(self, entries: list[LoraEntry], version: int = 0):
        self.version = version
        self.entries = {e.file: e for e in entries}
        if len(self.entries) != len(entries):
            raise WorkflowError("LoRA-Katalog: doppelte Dateinamen.")

    @classmethod
    def load(cls, workflows_dir: Path) -> "LoraCatalog":
        """Fehlender Katalog = leerer Katalog (alles unbekannt); kaputter Katalog = Fehler."""
        p = Path(workflows_dir) / "lora_catalog.json"
        if not p.is_file():
            return cls([], 0)
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise WorkflowError(f"lora_catalog.json ist kein gueltiges JSON: {e}") from None
        return cls([_entry(d) for d in data.get("loras", [])], int(data.get("catalog_version", 0)))

    def get(self, file: str) -> LoraEntry | None:
        return self.entries.get(norm(file))

    def selectable_for(self, base: str, nsfw: bool = False) -> list[LoraEntry]:
        """Frei waehlbare LoRAs einer Basis; Erwachsenen-LoRAs nur, wenn der Auftrag Erwachsenen-Inhalt ist."""
        ok = ("neutral", "adult") if nsfw else ("neutral",)
        return [e for e in self.entries.values() if e.base == base and e.selectable and e.content in ok
                and e.test_status != "nicht_geeignet"]

    def unknown(self, files) -> list[str]:
        return sorted(norm(f) for f in files if norm(f) not in self.entries)

    def snapshot(self, file: str, strength: float, order: int, source: str) -> dict:
        """Protokollzeile fuer `meta["loras"]`; unbekannte Dateien bleiben mit Namen und Staerke erhalten."""
        e = self.get(file)
        row = {"file": norm(file), "sha256": e.sha256 if e else None, "strength": strength, "trigger": e.trigger if e else "",
               "base": e.base if e else "unbekannt", "license": e.license if e else "unbekannt, nicht freigegeben",
               "order": order, "source": source}
        return row

    def validate_selection(self, base: str, picks: list[dict], fixed: list[str] = (), commercial: bool = False,
                           available: set[str] | None = None, nsfw: bool = False) -> tuple[list[dict], list[str]]:
        """Prueft die frei gewaehlten LoRAs eines Auftrags. Gibt (bereinigte Auswahl, Warnungen) zurueck, sonst WorkflowError.

        `picks`: [{"file", "strength", "enabled"}]; ausgeschaltete Eintraege werden verworfen. `fixed`: feste Workflow-LoRAs (fuer Konfliktpruefung).
        `available`: Dateien, die ComfyUI kennt (None = nicht pruefbar). `nsfw`: Auftrag ist Erwachsenen-Inhalt (schon nach
        content_policy geprueft); nur dann sind Erwachsenen-LoRAs (content "adult") erlaubt.
        """
        on = [p for p in picks if p.get("enabled", True)]
        if len(on) > MAX_USER_LORAS:
            raise WorkflowError(f"Hoechstens {MAX_USER_LORAS} LoRAs gleichzeitig (8-GB-Grenze), gewaehlt: {len(on)}.")
        seen, out, warnings = set(), [], []
        for p in on:
            f = norm(p.get("file", ""))
            e = self.get(f)
            if e is None:
                raise WorkflowError(f"LoRA '{f}': unbekannt, nicht freigegeben (kein Eintrag in lora_catalog.json).")
            if f in seen:
                raise WorkflowError(f"LoRA '{f}' doppelt gewaehlt.")
            seen.add(f)
            if f in {norm(x) for x in fixed}:
                raise WorkflowError(f"LoRA '{f}' ist im Workflow schon fest eingebaut.")
            if e.base != base:
                raise WorkflowError(f"LoRA '{f}' ist fuer {e.base}, der Workflow nutzt {base}.")
            if e.test_status == "nicht_geeignet":
                raise WorkflowError(f"LoRA '{f}' ist als nicht geeignet markiert.")
            if e.content == "adult" and not nsfw:
                raise WorkflowError(f"LoRA '{f}' ist eine Erwachsenen-LoRA: nur mit Haken Erwachsenen-Inhalt (NSFW) und erfundenen "
                                    "erwachsenen Personen-Karten (docs/CONTENT_POLICY.md).")
            if e.content not in ("neutral", "adult"):
                raise WorkflowError(f"LoRA '{f}' ist eine Personen-LoRA: nicht frei waehlbar (docs/CONTENT_POLICY.md).")
            if not e.selectable:
                raise WorkflowError(f"LoRA '{f}' ist nur ueber ihren eigenen Workflow nutzbar" + (f" (braucht: {', '.join(e.needs)})." if e.needs else "."))
            if commercial and e.commercial is not True:
                raise WorkflowError(f"LoRA '{f}': Lizenz erlaubt keine kommerzielle Nutzung oder ist unbekannt ({e.license or 'unbekannt'}).")
            if available is not None and f not in {norm(a) for a in available}:
                raise WorkflowError(f"LoRA-Datei '{f}' fehlt in ComfyUI (Ordner loras/).")
            try:
                s = float(p.get("strength", e.strength["default"]))
            except (TypeError, ValueError):
                raise WorkflowError(f"LoRA '{f}': Staerke ist keine Zahl.") from None
            lo, hi = float(e.strength["min"]), float(e.strength["max"])
            if not lo <= s <= hi:
                raise WorkflowError(f"LoRA '{f}': Staerke {s:g} ausserhalb {lo:g} bis {hi:g}.")
            if e.test_status == "ungetestet":
                warnings.append(f"LoRA '{f}' ist ungetestet.")
            out.append({"file": f, "strength": s})
        names = {x["file"] for x in out} | {norm(x) for x in fixed}
        for x in out:
            e = self.entries[x["file"]]
            others = [self.get(n) for n in names if n != x["file"]]
            for c in e.conflicts:
                if c.startswith("type:"):
                    hit = [o.file for o in others if o and o.type == c[5:]]
                else:
                    hit = [n for n in names if n == norm(c)]
                if hit:
                    warnings.append(f"LoRA '{x['file']}' vertraegt sich nicht mit {', '.join(hit)} ({c}).")
        total = sum(abs(x["strength"]) for x in out)
        if total > STRENGTH_SUM_WARN:
            warnings.append(f"Summe der Staerken {total:g} (ueber {STRENGTH_SUM_WARN:g}): Bild kann verfaelscht werden.")
        return out, warnings


# --- Datei- und Header-Pruefung (nur lesend) ---
def read_header(path: Path) -> dict:
    with Path(path).open("rb") as fh:
        n = struct.unpack("<Q", fh.read(8))[0]
        if n > 100_000_000:
            raise WorkflowError(f"{Path(path).name}: Safetensors-Header unplausibel.")
        return json.loads(fh.read(n))


_HINTS = (  # (Teilstring in Header-Metadaten) -> vertraegliche Basen
    ("flux2_klein_9b", {"flux2_klein_9b"}), ("flux.2-klein-base-9b", {"flux2_klein_9b"}), ("flux-community/flux.2-klein", {"flux2_klein_9b", "flux2_klein_4b"}),
    ("qwen_image_2", {"qwen_image_2"}), ("fal/krea-2", {"krea2"}), ("krea2", {"krea2"}), ("krea-2", {"krea2"}),
    ("minimax_h3_image", {"h3_image"}), ("minimax-h3", {"h3_image", "h3_video"}), ("minimax_h3", {"h3_video", "h3_image"}),
)


def base_hint(path: Path) -> set[str] | None:
    """Vertraegliche Katalog-Basen laut Header-Metadaten; None, wenn der Header nichts Eindeutiges sagt."""
    meta = read_header(path).get("__metadata__", {}) or {}
    text = " ".join(str(meta.get(k, "")) for k in ("ss_base_model_version", "base_model", "modelspec.architecture")).lower()
    for key, bases in _HINTS:
        if key in text:
            return bases
    return None


def list_lora_files(lora_dir: Path) -> list[str]:
    d = Path(lora_dir)
    return sorted(p.relative_to(d).as_posix() for p in d.rglob("*.safetensors")) if d.is_dir() else []


def problems(cat: LoraCatalog, lora_dir: Path, check_hash: bool = False) -> dict:
    """Vergleicht Katalog und Ordner: fehlende Dateien, unbekannte Dateien, Basis-Widersprueche, Hash-Abweichungen, fehlende Hashes."""
    from .results import sha256_file
    d = Path(lora_dir)
    files = set(list_lora_files(d))
    out = {"missing": sorted(set(cat.entries) - files), "unknown": cat.unknown(files), "base_mismatch": [], "hash_mismatch": [], "no_hash": []}
    for f in sorted(files & set(cat.entries)):
        e = cat.entries[f]
        hint = base_hint(d / f)
        if hint is not None and e.base not in hint:
            out["base_mismatch"].append(f"{f}: Katalog {e.base}, Header {sorted(hint)}")
        if not e.sha256:
            out["no_hash"].append(f)
        elif check_hash and sha256_file(d / f) != e.sha256:
            out["hash_mismatch"].append(f)
    return out
