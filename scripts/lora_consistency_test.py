"""Test einer Klein-9B-Edit-LoRA (z. B. Konsistenz) gegen Stärke 0: Gesichtsähnlichkeit zur Referenz, je Seed.
Nimmt die Vorlage workflows/flux2/9b_style_pulpkhor_1.json und tauscht nur die LoRA.
Aufruf: .venv/bin/python scripts/lora_consistency_test.py --lora NAME.safetensors --ref BILD --out DIR [--prompt TEXT]
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402
from no0bz_production_studio.qc.face import FaceEngine, cosine  # noqa: E402
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("--lora", required=True)
a.add_argument("--ref", required=True)
a.add_argument("--out", required=True)
a.add_argument("--prompt", default="The woman sits on a wooden bench in an autumn park and reads a book. Keep her face, hair, tattoos and clothing.")
a.add_argument("--strengths", default="0,1")
a.add_argument("--seeds", default="1,2")
o = a.parse_args()
out = Path(o.out)
out.mkdir(parents=True, exist_ok=True)
s = load_settings()
cl = ComfyClient(s.comfy_url)
reg = WorkflowRegistry(s.workflows_dir)
spec = reg.get("flux2_9b.style_pulpkhor.1")
fe = FaceEngine()
ref_emb = fe.faces(o.ref)[0].embedding
up = cl.upload_image(o.ref)
rows = []
for st in [float(x) for x in o.strengths.split(",")]:
    for seed in [int(x) for x in o.seeds.split(",")]:
        wf = spec.render({"PROMPT": o.prompt, "SEED": seed, "WIDTH": 768, "HEIGHT": 1152, "REF1": up, "STRENGTH": st})
        wf["300"]["inputs"]["lora_name"] = o.lora
        import time
        t0 = time.time()
        im = cl.wait(cl.queue(wf))[-1]
        p = out / f"{Path(o.lora).stem}_s{st:g}_seed{seed}.png"
        p.write_bytes(cl.fetch_image(im))
        sim = None
        try:
            fs = fe.faces(str(p))
            sim = round(max(cosine(ref_emb, f.embedding) for f in fs), 3) if fs else None
        except Exception as e:
            print("QC-Fehler", e)
        rows.append({"lora": o.lora, "strength": st, "seed": seed, "sim": sim, "s": round(time.time() - t0, 1), "file": p.name})
        print(rows[-1], flush=True)
(out / f"{Path(o.lora).stem}.json").write_text(json.dumps(rows, indent=1))
