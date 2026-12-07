"""Test einer Illustrious-LoRA auf sdxl.noobai.t2i.1: je Prompt/Seed ohne und mit LoRA.
Aufruf: .venv/bin/python scripts/sdxl_lora_test.py --out DIR --lora DATEI --trigger "G-cartoon" [--strength 1.0] [--seeds 1,2]"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402
from no0bz_production_studio.engine import Engine, GenerationRequest  # noqa: E402
from no0bz_production_studio.results import ResultStore  # noqa: E402
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("--out", required=True)
a.add_argument("--lora", required=True)
a.add_argument("--trigger", default="")
a.add_argument("--strength", type=float, default=1.0)
a.add_argument("--seeds", default="1,2")
o = a.parse_args()
s = load_settings()
out = Path(o.out)
eng = Engine(ComfyClient(s.comfy_url), WorkflowRegistry(s.workflows_dir), ResultStore(out / "_store"))
Q = ", masterpiece, best quality, newest, absurdres, highres"
PROMPTS = {
    "park": "1girl, adult woman, long blonde hair, black oversized t-shirt, black cargo pants, boots, sitting on a park bench, reading a book, autumn leaves, sunlight, full body" + Q,
    "action": "1boy, adult man, dynamic pose, city rooftop at night, cape, wind, looking at viewer" + Q,
}
rows = []
for name, p in PROMPTS.items():
    for seed in [int(x) for x in o.seeds.split(",")]:
        for tag, loras, text in (("ohne", [], p), ("lora", [{"file": o.lora, "strength": o.strength, "enabled": True}], (o.trigger + ", " + p) if o.trigger else p)):
            r = eng.generate(GenerationRequest(scene=text, refs=[], fmt="3:4", seed=seed, project="sdxl", name=f"{name}_{tag}", workflow_id="sdxl.noobai.t2i.1",
                                               engine="sdxl", raw_prompt=True, loras=loras))[0]
            meta = json.loads(Path(r["path"]).with_suffix(".json").read_text())
            rows.append({"prompt": name, "seed": seed, "variant": tag, "s": meta["duration_s"], "path": r["path"], "warnings": r["warnings"], "loras": meta.get("loras")})
            print(rows[-1], flush=True)
            (out / "results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
