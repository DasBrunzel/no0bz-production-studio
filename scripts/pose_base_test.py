"""Pose-Test: echte DWPose-Map aus einem Foto (pose.extract.1), dann Vergleich distilled Q8 gegen Klein-Base-9B (jeweils mit Pose-LoRA).

Phase 1  extract: --photos A.png,B.png ...  -> <out>/maps/<name>.png (Engine, Workflow pose.extract.1)
Phase 2  run:     --maps maps/*.png --ref REFERENZ --workflows flux2_9b.pose_ref.2,flux2_9b_base.pose_ref.2 --seeds 1,2
Ergebnis: <out>/results.json (Gesichtsaehnlichkeit zur Referenz, Zeit je Bild), Bilder in <out>/<workflow>/.
Aufruf: .venv/bin/python scripts/pose_base_test.py extract --out DIR --photos ... | run --out DIR --ref BILD --maps ...
"""
import argparse
import json
import shutil
import sys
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
a.add_argument("phase", choices=["extract", "run"])
a.add_argument("--out", required=True)
a.add_argument("--photos", default="")
a.add_argument("--maps", default="")
a.add_argument("--ref", default="")
a.add_argument("--workflows", default="flux2_9b.pose_ref.2,flux2_9b_base.pose_ref.2")
a.add_argument("--seeds", default="1,2")
a.add_argument("--fmt", default="3:4")
a.add_argument("--steps", type=int, default=0)
a.add_argument("--cfg", type=float, default=0)
a.add_argument("--prompt", default="a woman in a sunny park, photo")
o = a.parse_args()
s = load_settings()
out = Path(o.out)
out.mkdir(parents=True, exist_ok=True)
eng = Engine(ComfyClient(s.comfy_url), WorkflowRegistry(s.workflows_dir), ResultStore(out / "_store"))

if o.phase == "extract":
    (out / "maps").mkdir(exist_ok=True)
    for ph in o.photos.split(","):
        r = eng.generate(GenerationRequest(scene="pose", refs=[Reference(ph, "object", "")], fmt="1:1", seed=1, project="maps", name=Path(ph).stem,
                                           workflow_id="pose.extract.1", raw_prompt=True))[0]
        dst = out / "maps" / (Path(ph).stem + ".png")
        shutil.copy(r["path"], dst)
        print(dst, r["warnings"], flush=True)
else:
    from no0bz_production_studio.qc.face import FaceEngine, cosine
    fe = FaceEngine()
    ref_emb = fe.faces(o.ref)[0].embedding
    rows = []
    for wid in o.workflows.split(","):
        for m in o.maps.split(","):
            for seed in [int(x) for x in o.seeds.split(",")]:
                v = {}
                if o.steps and "base" in wid:
                    v["STEPS"] = o.steps
                if o.cfg and "base" in wid:
                    v["CFG"] = o.cfg
                req = GenerationRequest(scene=o.prompt, refs=[Reference(m, "object", ""), Reference(o.ref, "character", "")], fmt=o.fmt, seed=seed,
                                        project=wid.replace(".", "_"), name=Path(m).stem, workflow_id=wid, vars=v or None, raw_prompt=True)
                r = eng.generate(req)[0]
                meta = json.loads(Path(r["path"]).with_suffix(".json").read_text())
                faces = fe.faces(r["path"])
                sim = round(max(cosine(ref_emb, f.embedding) for f in faces), 3) if faces else None
                rows.append({"workflow": wid, "map": Path(m).stem, "seed": seed, "sim": sim, "s": meta["duration_s"], "path": r["path"], "vars": v})
                print(rows[-1], flush=True)
                (out / "results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
