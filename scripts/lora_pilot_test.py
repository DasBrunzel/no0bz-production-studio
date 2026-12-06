"""Pilot der LoRA-Auswahl (LORAS-Slot): Klein 9B mit 1 Referenz, ohne LoRA / einzeln / zwei gleichzeitig, Gesichtsaehnlichkeit je Lauf.

Laeuft ueber die Studio-Engine (Preflight, Slot, Protokoll) gegen das laufende ComfyUI.
Aufruf: .venv/bin/python scripts/lora_pilot_test.py --ref BILD --out DIR [--seeds 1,2]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402
from no0bz_production_studio.engine import Engine, GenerationRequest  # noqa: E402
from no0bz_production_studio.qc.face import FaceEngine, cosine  # noqa: E402
from no0bz_production_studio.results import ResultStore  # noqa: E402
from no0bz_production_studio.roles import Reference  # noqa: E402
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("--ref", required=True)
a.add_argument("--out", required=True)
a.add_argument("--seeds", default="1,2")
a.add_argument("--prompt", default="The woman sits on a wooden bench in an autumn park and reads a book. Keep her face, hair, tattoos and clothing.")
o = a.parse_args()
s = load_settings()
cl = ComfyClient(s.comfy_url)
eng = Engine(cl, WorkflowRegistry(s.workflows_dir), ResultStore(Path(o.out)))
fe = FaceEngine()
ref_emb = fe.faces(o.ref)[0].embedding
CONS, REAL = "dx8152_flux2_klein9b_consistency_v2.safetensors", "CIV_ultra_real_v5_pro__ultra_real_v5_pro.safetensors"
conds = {"A_ohne": [], "B_consistency": [{"file": CONS, "strength": 1.0}], "C_ultrareal": [{"file": REAL, "strength": 0.6}],
         "D_beide": [{"file": CONS, "strength": 1.0}, {"file": REAL, "strength": 0.6}]}
rows = []
for name, loras in conds.items():
    for seed in [int(x) for x in o.seeds.split(",")]:
        req = GenerationRequest(scene=o.prompt, refs=[Reference(o.ref, "character", "Jessy")], fmt="3:4", seed=seed, project="pilot", name=name,
                                workflow_id="flux2_9b.multiref.1", loras=loras, raw_prompt=True)
        r = engine_res = eng.generate(req)[0]
        meta = json.loads(Path(r["path"]).with_suffix(".json").read_text())
        faces = fe.faces(r["path"])
        sim = round(max(cosine(ref_emb, f.embedding) for f in faces), 3) if faces else None
        rows.append({"cond": name, "seed": seed, "sim": sim, "s": meta["duration_s"], "loras": [(x["file"], x["strength"], x["source"], x["order"]) for x in meta["loras"]], "warnings": meta["warnings"]})
        print(rows[-1], flush=True)
Path(o.out, "pilot.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
