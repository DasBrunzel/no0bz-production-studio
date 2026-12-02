"""Unbeaufsichtigte Optimierungs-Reihe fuer den H3-Ref2VA-Schritt (Park-Szene mit 5 Personen, Ort, Requisite, Tanzvideo, Musik; Basis ohne LTX).

Ziel: herausfinden, mit welcher Einstellung das gelbe Punktraster (H3-Artefakt, seed-abhaengig) am seltensten auftritt.
Je Konfiguration mehrere Seeds; jeder Clip wird mit scripts/dotscore.py bewertet (Anteil heller gelbgruener Pixel, sauber < 0,002) und gespeichert.
ComfyUI wird zwischen den Konfigurationen neu gestartet (RAM). Ergebnis: OUT/optimierung.jsonl und OUT/<konfig>_s<seed>.mp4.
Aufruf (Repo-Wurzel): PYTHONPATH=src python scripts/h3_optimize.py --out DIR [--seeds 21 22 23 24] [--stop-at 16:30]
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

BILDER = Path.home() / "code/no0bz-reference-studio/Bilder"
REFS = [BILDER / "ref/Lena-Berger/Lena-Berger_ganzkoerper.png", BILDER / "ref/Carmen-Delgado/Carmen-Delgado_ganzkoerper.png",
        BILDER / "ref/Marcus-Osei/Marcus-Osei_ganzkoerper.png", BILDER / "ref/Walter-Brandt/Walter-Brandt_ganzkoerper.png",
        BILDER / "ref/Noah-Becker/Noah-Becker_ganzkoerper.png", BILDER / "orte/Central-Park-NY/orte_central-park_v02.png",
        BILDER / "requsiten/Boombox-Retro/requisiten_boombox_v01.png"]
AUDIO = BILDER / "Downloads/tanzen.mp3"
VIDEO = BILDER / "Downloads/tanzen.mp4"
LORA_NEW = "minimax_h3/minimax_h3_turbo_4step_ema_ckpt850_pruned_comfyui.safetensors"
LORA_OLD = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"
# name -> Aenderungen am Standard (Lora, Staerke, Schritte, Sampler, Scheduler)
CONFIGS = {
    "A_standard": {},
    "B_lora_v01": {"lora": LORA_OLD},
    "C_6schritte": {"steps": 6},
    "D_lora08": {"strength": 0.8},
    "E_euler_simple": {"sampler": "euler", "scheduler": "simple"},
}


def build(c, uploaded, audio, vid, prompt, frames, seed, opt):
    wf = h3_video_hd(len(uploaded), audio=True, lite=True)
    s = json.dumps(wf)
    vals = {"PROMPT": prompt, "SEED": seed, "VID_W": 640, "VID_H": 352, "FRAMES": frames, "AUDIO": audio, "AUDIO_SECS": round(frames / 24, 2)}
    vals.update({f"REF{i + 1}": n for i, n in enumerate(uploaded)})
    for k, v in vals.items():
        s = s.replace('"{{%s}}"' % k, json.dumps(v))
    g = json.loads(s)
    g["4"]["inputs"]["lora_name"] = opt.get("lora", LORA_NEW)
    g["4"]["inputs"]["strength_model"] = opt.get("strength", 1.0)
    g["8"]["inputs"]["steps"] = opt.get("steps", 4)
    g["8"]["inputs"]["scheduler"] = opt.get("scheduler", "beta")
    g["7"]["inputs"]["sampler_name"] = opt.get("sampler", "er_sde")
    ref_video.add_to_workflow(g, [vid], "5")
    g["15"]["inputs"]["filename_prefix"] = "video/optimierung"
    return g


def restart_comfy():
    pid = subprocess.run("ss -ltnp 2>/dev/null | grep ':8188' | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2", shell=True, capture_output=True, text=True).stdout.strip()
    if pid:
        os.kill(int(pid), 15)
    time.sleep(8)
    subprocess.Popen(["bash", str(ROOT / "scripts/linux/start_comfyui.sh")], stdout=open("/tmp/comfy_optimize.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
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
    a.add_argument("--seeds", nargs="+", type=int, default=[21, 22, 23, 24])
    a.add_argument("--frames", type=int, default=243)
    a.add_argument("--stop-at", default="16:30")
    a.add_argument("--tag", default="", help="Zusatz fuer Name/Dateien (z. B. 15s), damit Ergebnisse nicht mit anderen Laeufen kollidieren")
    a.add_argument("--configs", nargs="*", default=list(CONFIGS))
    o = a.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    prompt = (out / "park_5p_prompt.txt").read_text("utf-8")
    prepared = out / "tanzen_ref24.mp4"
    if not prepared.is_file():
        ref_video.prepare(VIDEO, prepared, 12.0, 640 * 352)
    stop_h, stop_m = map(int, o.stop_at.split(":"))
    restart_comfy()
    done = set()
    jl = out / "optimierung.jsonl"
    if jl.is_file():
        done = {(json.loads(x)["config"], json.loads(x)["seed"]) for x in jl.read_text("utf-8").splitlines() if x.strip() and json.loads(x).get("ok")}
    for name in o.configs:
        opt = CONFIGS[name]
        c = ComfyClient(load_settings().comfy_url)
        uploaded = [c.upload_image(str(p)) for p in REFS]
        audio = c.upload_image(str(AUDIO))
        vid = c.upload_image(str(prepared))
        for seed in o.seeds:
            rname = name + o.tag
            if (rname, seed) in done:
                continue
            now = datetime.now()
            if (now.hour, now.minute) >= (stop_h, stop_m):
                print("Stoppzeit erreicht", flush=True)
                return
            rec = {"config": rname, "opt": opt, "seed": seed, "ok": False, "frames": o.frames}
            t0 = time.time()
            try:
                files = c.wait(c.queue(build(name, uploaded, audio, vid, prompt, o.frames, seed, opt)), timeout=3600)
                vids = [f for f in files if f["filename"].startswith("optimierung") and f["filename"].endswith(".mp4")]  # nicht das LoadVideo-Vorschaubild
                if vids:
                    p = out / f"{rname}_s{seed}.mp4"
                    p.write_bytes(c.fetch_image(vids[-1]))
                    rec["ok"] = True
                    rec["mean"], rec["max"] = score(str(p))
            except Exception as e:
                rec["error"] = str(e)[:300]
                restart_comfy()
                c = ComfyClient(load_settings().comfy_url)
                uploaded = [c.upload_image(str(p)) for p in REFS]
                audio = c.upload_image(str(AUDIO))
                vid = c.upload_image(str(prepared))
            rec["seconds"] = round(time.time() - t0)
            rec["time"] = datetime.now().strftime("%H:%M:%S")
            with open(out / "optimierung.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(rec, flush=True)
        restart_comfy()
    print("FERTIG", flush=True)


if __name__ == "__main__":
    main()
