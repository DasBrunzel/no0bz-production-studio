"""Workflow-Manifest laden, Workflow passend waehlen und Platzhalter fuellen."""
import json
import re
from dataclasses import dataclass
from pathlib import Path

from .errors import WorkflowError

_PLACEHOLDER = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
_INT = {"SEED", "WIDTH", "HEIGHT", "SHEET_W", "SHEET_H", "STEPS", "VID_W", "VID_H", "FRAMES"}
_FLOAT = {"DENOISE", "MEGAPIXELS", "STRENGTH", "SCENE_MP", "AUDIO_SECS", "BOOST"}


@dataclass
class WorkflowSpec:
    data: dict
    path: Path

    id = property(lambda s: s.data["id"])
    engine = property(lambda s: s.data["engine"])
    mode = property(lambda s: s.data["mode"])
    version = property(lambda s: s.data["version"])
    size_from = property(lambda s: s.data["size_from"])
    nodes = property(lambda s: s.data["nodes"])
    models = property(lambda s: s.data["models"])
    vars = property(lambda s: s.data.get("vars", []))
    defaults = property(lambda s: s.data.get("defaults", {}))
    n_refs = property(lambda s: s.data["refs"]["max"])

    def render(self, values: dict) -> dict:
        """Ersetzt {{NAME}}. Zahlen bleiben Zahlen, Texte werden JSON-sicher eingesetzt."""
        text = self.path.read_text(encoding="utf-8")
        needed = set(_PLACEHOLDER.findall(text))
        missing = needed - set(values)
        if missing:
            raise WorkflowError(f"Fuer Workflow {self.id} fehlen Werte: {', '.join(sorted(missing))}")

        def sub(m):
            k = m.group(1)
            v = values[k]
            if k in _INT:
                return str(int(v))
            if k in _FLOAT:
                return repr(float(v))
            return json.dumps(str(v))[1:-1]
        return json.loads(_PLACEHOLDER.sub(sub, text))


class WorkflowRegistry:
    def __init__(self, workflows_dir: Path):
        self.dir = Path(workflows_dir)
        mf = self.dir / "manifest.json"
        if not mf.is_file():
            raise WorkflowError(f"Manifest fehlt: {mf}")
        self.specs = [WorkflowSpec(w, self.dir / w["file"]) for w in json.loads(mf.read_text("utf-8"))["workflows"]]
        for s in self.specs:
            if not s.path.is_file():
                raise WorkflowError(f"Workflow-Datei fehlt: {s.path}")

    def get(self, wf_id: str) -> WorkflowSpec:
        for s in self.specs:
            if s.id == wf_id:
                return s
        raise WorkflowError(f"Unbekannter Workflow '{wf_id}'. Bekannt: {', '.join(s.id for s in self.specs)}")

    def select(self, engine: str, mode: str, n_refs: int) -> WorkflowSpec:
        for s in self.specs:
            if s.engine == engine and s.mode == mode and s.data["refs"]["min"] <= n_refs <= s.data["refs"]["max"]:
                if mode == "generate" or n_refs == s.n_refs:
                    return s
        raise WorkflowError(f"Kein Workflow fuer Engine '{engine}', Modus '{mode}' mit {n_refs} Referenz(en).")
