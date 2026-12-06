"""Test h3image.pose_transfer.1: Bild 1 = Pose-Foto, Bild 2 = Figur; Gesichtsaehnlichkeit zur Figur, Zeit je Bild.
Aufruf: .venv/bin/python scripts/pose_transfer_test.py --out DIR --char BILD --poses A.png,B.png --seeds 1,2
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
a.add_argument("--out", required=True)
a.add_argument("--char", required=True)
a.add_argument("--poses", required=True)
a.add_argument("--seeds", default="1,2")
a.add_argument("--fmt", default="3:4")
a.add_argument("--workflow", default="h3image.pose_transfer.1")
o = a.parse_args()
s = load_settings()
out = Path(o.out)
out.mkdir(parents=True, exist_ok=True)
eng = Engine(ComfyClient(s.comfy_url), WorkflowRegistry(s.workflows_dir), ResultStore(out / "_store"))
fe = FaceEngine()
ref_emb = fe.faces(o.char)[0].embedding
PROMPT = "Put the person/character from <Picture 2> into the reference pose shown in <Picture 1>. Preserve the background from <Picture 2>."
rows = []
for pose in o.poses.split(","):
    for seed in [int(x) for x in o.seeds.split(",")]:
        req = GenerationRequest(scene=PROMPT, refs=[Reference(pose, "object", ""), Reference(o.char, "character", "")], fmt=o.fmt, seed=seed,
                                project="pose_transfer", name=Path(pose).stem, workflow_id=o.workflow, raw_prompt=True)
        r = eng.generate(req)[0]
        meta = json.loads(Path(r["path"]).with_suffix(".json").read_text())
        faces = fe.faces(r["path"])
        sim = round(max(cosine(ref_emb, f.embedding) for f in faces), 3) if faces else None
        rows.append({"pose": Path(pose).stem, "seed": seed, "sim": sim, "s": meta["duration_s"], "path": r["path"]})
        print(rows[-1], flush=True)
        (out / "results.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
