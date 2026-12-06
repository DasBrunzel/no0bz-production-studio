"""Test H3 Style Transfer LoRA (Ashmotv, DS-1080) mit Ref2VA: Stilreferenz = Bild (<Picture 1>), reiner Inhalts-Prompt, 672x384, 73 Bilder.
Konfigurationen: S_a nur Style-LoRA (28 Schritte, res_multistep/beta, wie Modellkarte), S_b Style-LoRA + Turbo v0.1 (8 Schritte), S_c Turbo ohne Style-LoRA (Vergleich).
Aufruf (Repo-Wurzel): PYTHONPATH=src python scripts/h3_style_test.py --out DIR --style BILD [--seeds 1 2]"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from h3_turbo_compare import V01, restart_comfy  # noqa: E402
from make_test_workflows import h3_video_hd  # noqa: E402
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402
from dotscore import score  # noqa: E402

STYLE_LORA = "h3_style_transfer_DS_step1080.safetensors"
WORDS = "anime illustration, flat colors, bold outlines."
CONTENT = ("[Shot 1] A wide shot captures a woman with long blonde hair and a black shirt walking slowly along a "
           "path in an autumn park, past a wooden bench, leaves drifting down. She turns her head and smiles. The camera pans to follow her.")
PROMPT = PROMPT_PLAIN = ""
CONFIGS = ["S_a_style_28", "S_b_style_turbo_8", "S_c_turbo_ohne_style"]


def set_prompts(words, content):
    global PROMPT, PROMPT_PLAIN
    PROMPT = f"Styl3_transf3r, Use <Picture 1> as the exact style reference. {words}\nintegrated_multimodal_description: {content}"
    PROMPT_PLAIN = f"integrated_multimodal_description: {content}"


def build(name, ref, seed):
    s = json.dumps(h3_video_hd(1, audio=False, lite=True))
    vals = {"PROMPT": PROMPT_PLAIN if name == "S_c_turbo_ohne_style" else PROMPT, "SEED": seed, "VID_W": 672, "VID_H": 384, "FRAMES": 73, "REF1": ref}
    for k, v in vals.items():
        s = s.replace('"{{%s}}"' % k, json.dumps(v))
    g = json.loads(s)
    g["15"]["inputs"]["filename_prefix"] = "video/styletest"
    if name == "S_a_style_28":
        g["4"]["inputs"]["lora_name"] = STYLE_LORA
        g["8"]["inputs"].update(steps=28, scheduler="beta")
        g["7"]["inputs"]["sampler_name"] = "res_multistep"
    elif name == "S_b_style_turbo_8":
        g["41"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["4", 0], "lora_name": STYLE_LORA, "strength_model": 1.0}}
        g["8"]["inputs"].update(steps=8, model=["41", 0])
        g["9"]["inputs"]["model"] = ["41", 0]
        g["10"]["inputs"]["guider"] = ["9", 0]
    else:
        g["8"]["inputs"]["steps"] = 4
    return g


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--style", required=True)
    a.add_argument("--words", default=WORDS, help="Stil-Stichworte im Prompt")
    a.add_argument("--content", default=CONTENT, help="Inhaltsbeschreibung ([Shot 1] ...)")
    a.add_argument("--seeds", nargs="+", type=int, default=[1, 2])
    o = a.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    set_prompts(o.words, o.content)
    for seed in o.seeds:
        for name in CONFIGS:
            restart_comfy()
            c = ComfyClient(load_settings().comfy_url)
            ref = c.upload_image(o.style)
            rec = {"config": name, "seed": seed, "ok": False}
            t0 = time.time()
            try:
                files = c.wait(c.queue(build(name, ref, seed)), timeout=3600)
                vids = [f for f in files if f["filename"].startswith("styletest") and f["filename"].endswith(".mp4")]
                if vids:
                    p = out / f"{name}_s{seed}.mp4"
                    p.write_bytes(c.fetch_image(vids[-1]))
                    rec["ok"] = True
                    rec["dots_mean"], rec["dots_max"] = score(str(p))
            except Exception as e:
                rec["error"] = str(e)[:300]
            rec["seconds"] = round(time.time() - t0)
            with open(out / "styletest.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(rec, flush=True)
    print("FERTIG", flush=True)


if __name__ == "__main__":
    main()
