"""Test sdxl.noobai.t2i.1: Anime-/Comic-Prompts, mehrere Seeds. Aufruf: .venv/bin/python scripts/sdxl_test.py --out DIR [--seeds 1,2]"""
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
a.add_argument("--seeds", default="1,2")
o = a.parse_args()
s = load_settings()
out = Path(o.out)
eng = Engine(ComfyClient(s.comfy_url), WorkflowRegistry(s.workflows_dir), ResultStore(out / "_store"))
Q = ", masterpiece, best quality, newest, absurdres, highres"
PROMPTS = {
    "anime_park": "1girl, adult woman, long blonde hair, black oversized t-shirt, black cargo pants, boots, sitting on a park bench, reading a book, autumn leaves, sunlight, full body" + Q,
    "comic_action": "1boy, adult man, dynamic pose, comic book style, bold ink lines, halftone, city rooftop at night, cape, speed lines" + Q,
    "portrait_flat": "1girl, adult woman, close-up portrait, short pink hair, green eyes, smile, flat color, simple background" + Q,
}
rows = []
for name, p in PROMPTS.items():
    for seed in [int(x) for x in o.seeds.split(",")]:
        r = eng.generate(GenerationRequest(scene=p, refs=[], fmt="3:4", seed=seed, project="sdxl", name=name, workflow_id="sdxl.noobai.t2i.1",
                                           engine="sdxl", raw_prompt=True))[0]
        meta = json.loads(Path(r["path"]).with_suffix(".json").read_text())
        rows.append({"prompt": name, "seed": seed, "s": meta["duration_s"], "path": r["path"], "warnings": r["warnings"]})
        print(rows[-1], flush=True)
        (out / "results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
