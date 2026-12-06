"""Vergleich H3-Ref2VA-Turbo-LoRA v0.1 (4 Schritte, Standard) gegen v1.1 (8 Schritte, 768p) mit gleichen Seeds (Basis ohne LTX, 640x352).
Verkleinerter Aufbau (Bilder/ der 5 Personen sind nicht mehr vorhanden): 3 Bilder (Jessy Ganzkoerper, Portrait, Ort), Tanzvideo, Musik.
Bewertung je Clip mit scripts/dotscore.py (Punktraster: sauber < 0,002, Punkte > 0,004). ComfyUI wird vor jedem Lauf neu gestartet (RAM).
Aufruf (Repo-Wurzel): PYTHONPATH=src python scripts/h3_turbo_compare.py --out DIR [--seeds 11 12 13 7] [--frames 243]
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from dotscore import score  # noqa: E402
from make_test_workflows import h3_video_hd  # noqa: E402
from no0bz_production_studio import ref_video  # noqa: E402
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402

REFS = [ROOT / "Bilder/ref/Jessy-Fraser/JESSY_ganzkoerper.png", ROOT / "Bilder/ref/Jessy-Fraser/JESSY_portrait.png",
        ROOT / "Bilder/orte/TEST_szene_buch.png"]
VIDEO = Path.home() / "Downloads/tanzen.mp4"
AUDIO = Path.home() / "no0bz-reference-studio-comfyui/ComfyUI/input/tanzen.mp3"
PROMPT = ("Image 1 shows the woman Jessy in full body, image 2 her face, image 3 a sunny park bench scene. Jessy dances on the park path "
          "next to the bench from image 3, copying the dance moves of <Video 1>, to the music of <Audio 1>. Static medium wide shot, "
          "daylight, natural colors, photo.")
V01 = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"
V11 = "minimax_h3_ref2v_turbo_8step_v1.1_768p_comfyui_bf16.safetensors"
CONFIGS = {"A_v01_4step": {"lora": V01, "steps": 4}, "B_v11_8step": {"lora": V11, "steps": 8}}


def build(uploaded, audio, vid, frames, seed, opt):
    s = json.dumps(h3_video_hd(len(uploaded), audio=True, lite=True))
    vals = {"PROMPT": PROMPT, "SEED": seed, "VID_W": 640, "VID_H": 352, "FRAMES": frames, "AUDIO": audio, "AUDIO_SECS": round(frames / 24, 2)}
    vals.update({f"REF{i + 1}": n for i, n in enumerate(uploaded)})
    for k, v in vals.items():
        s = s.replace('"{{%s}}"' % k, json.dumps(v))
    g = json.loads(s)
    g["4"]["inputs"]["lora_name"] = opt["lora"]
    g["8"]["inputs"]["steps"] = opt["steps"]
    ref_video.add_to_workflow(g, [vid], "5")
    g["15"]["inputs"]["filename_prefix"] = "video/turbocompare"
    return g


def restart_comfy():
    pid = subprocess.run("ss -ltnp 2>/dev/null | grep ':8188' | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2", shell=True, capture_output=True, text=True).stdout.strip()
    if pid:
        os.kill(int(pid), 15)
        time.sleep(8)
    subprocess.Popen(["bash", str(ROOT / "scripts/linux/start_comfyui.sh")], stdout=open("/tmp/comfy_turbocompare.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(60):
        time.sleep(5)
        try:
            urllib.request.urlopen(load_settings().comfy_url + "/queue", timeout=5)
            return
        except Exception:
            continue


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--seeds", nargs="+", type=int, default=[11, 12, 13, 7])
    a.add_argument("--frames", type=int, default=243)
    o = a.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    prepared = out / "tanzen_ref24.mp4"
    if not prepared.is_file():
        ref_video.prepare(VIDEO, prepared, 12.0, 640 * 352)
    jl = out / "turbocompare.jsonl"
    done = set()
    if jl.is_file():
        done = {(json.loads(x)["config"], json.loads(x)["seed"]) for x in jl.read_text("utf-8").splitlines() if x.strip() and json.loads(x).get("ok")}
    for seed in o.seeds:
        for name, opt in CONFIGS.items():
            if (name, seed) in done:
                continue
            restart_comfy()
            c = ComfyClient(load_settings().comfy_url)
            uploaded = [c.upload_image(str(p)) for p in REFS]
            audio = c.upload_image(str(AUDIO))
            vid = c.upload_image(str(prepared))
            rec = {"config": name, "opt": opt, "seed": seed, "ok": False, "frames": o.frames}
            t0 = time.time()
            try:
                files = c.wait(c.queue(build(uploaded, audio, vid, o.frames, seed, opt)), timeout=3600)
                vids = [f for f in files if f["filename"].startswith("turbocompare") and f["filename"].endswith(".mp4")]
                if vids:
                    p = out / f"{name}_s{seed}.mp4"
                    p.write_bytes(c.fetch_image(vids[-1]))
                    rec["ok"] = True
                    rec["mean"], rec["max"] = score(str(p))
            except Exception as e:
                rec["error"] = str(e)[:300]
            rec["seconds"] = round(time.time() - t0)
            rec["time"] = datetime.now().strftime("%H:%M:%S")
            with open(jl, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(rec, flush=True)
    print("FERTIG", flush=True)


if __name__ == "__main__":
    main()
