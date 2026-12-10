"""Reihen-Test neuer LoRAs: je LoRA ein Lauf mit festem Seed, dazu je Gruppe ein Vergleichslauf ohne LoRA.

Laeuft ueber die Studio-Engine (Preflight, Slot, Protokoll) gegen das laufende ComfyUI. Plan als JSON:
  [{"group": "T_szene", "workflow": "krea2.lora_t2i.0", "prompt": "...", "fmt": "9:16",
    "runs": [{"name": "ohne", "loras": []}, {"name": "sumi", "loras": [{"file": "...", "strength": 0.9}], "trigger": "sumi_neon style"}]}]
Optional je Gruppe: "refs" [[pfad, rolle], ...], "vars" {...}; je Lauf "nsfw": true (Erwachsenen-LoRA, nur erfundene Erwachsene).
Der Trigger wird vor den Prompt gesetzt. Ergebnis: <out>/lora_batch.json (eine Zeile je Lauf, auch Fehler).
Aufruf: .venv/bin/python scripts/lora_batch_test.py --plan PLAN.json --project NAME [--seed 424242] [--only GRUPPE,...]
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402
from no0bz_production_studio.engine import Engine, GenerationRequest  # noqa: E402
from no0bz_production_studio.results import ResultStore  # noqa: E402
from no0bz_production_studio.roles import Reference  # noqa: E402
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("--plan", required=True)
a.add_argument("--project", required=True)
a.add_argument("--seed", type=int, default=424242)
a.add_argument("--only", default="")
o = a.parse_args()
s = load_settings()
eng = Engine(ComfyClient(s.comfy_url), WorkflowRegistry(s.workflows_dir), ResultStore(s.data_dir))
only = {x for x in o.only.split(",") if x}
out = s.data_dir / o.project
out.mkdir(parents=True, exist_ok=True)
log = out / "lora_batch.json"
rows = json.loads(log.read_text()) if log.is_file() else []
for g in json.loads(Path(o.plan).read_text(encoding="utf-8")):
    if only and g["group"] not in only:
        continue
    refs = [Reference(p, role, "") for p, role in g.get("refs", [])]
    for r in g["runs"]:
        prompt = (r["trigger"] + ", " if r.get("trigger") else "") + g["prompt"]
        req = GenerationRequest(scene=prompt, refs=refs, fmt=g.get("fmt", "9:16"), seed=o.seed, project=o.project,
                                name=f"{g['group']}_{r['name']}", workflow_id=g["workflow"], loras=r.get("loras", []),
                                vars=g.get("vars"), raw_prompt=True, nsfw=bool(r.get("nsfw", False)))
        t0 = time.time()
        try:
            res = eng.generate(req)[0]
            meta = json.loads(Path(res["path"]).with_suffix(".json").read_text())
            row = {"group": g["group"], "run": r["name"], "ok": True, "path": res["path"], "s": meta.get("duration_s"),
                   "loras": [(x["file"], x["strength"], x["source"]) for x in meta.get("loras", [])], "warnings": meta.get("warnings", [])}
        except Exception as e:  # noqa: BLE001 - jeder Fehler wird protokolliert, die Reihe laeuft weiter
            row = {"group": g["group"], "run": r["name"], "ok": False, "error": f"{type(e).__name__}: {e}", "s": round(time.time() - t0, 1)}
        rows.append(row)
        log.write_text(json.dumps(rows, indent=1, ensure_ascii=False))
        print(json.dumps(row, ensure_ascii=False), flush=True)
