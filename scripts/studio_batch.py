"""Unbeaufsichtigte Studio-Laeufe (Video-Seite per API, Port 8766) nacheinander; ComfyUI wird zwischen den Laeufen neu gestartet (RAM).
Jeder Lauf: Auftrag per scripts/park_video_job.py, warten bis das Studio fertig ist, Ergebnis mit dotscore bewerten, Zeile in OUT/studio_batch.jsonl.
Aufruf: python scripts/studio_batch.py --out DIR [--stop-at 16:30]  (Laeufe stehen in RUNS)"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from dotscore import score  # noqa: E402
from h3_optimize import restart_comfy  # noqa: E402

DATA = Path.home() / "code/no0bz-reference-studio/Bilder/Data/video"
RUNS_STOP_ON_SUCCESS = True
# (Name, Workflow, Bilder, Seed, Zusatzoptionen)
RUNS = [  # Reihe 3: Obergrenze fuer "Voll" (RIFE + VSR) bei 7 Referenzen + Video, von oben nach unten
    ("sb_voll_8s_s11", "h3.ref2video_full_a.7", 192, 11, []),
    ("sb_voll_6s_s11", "h3.ref2video_full_a.7", 158, 11, []),
    ("sb_voll_5s_s11", "h3.ref2video_full_a.7", 124, 11, []),
]


def state():
    j = json.load(urllib.request.urlopen("http://127.0.0.1:8766/api/job", timeout=10))
    q = json.load(urllib.request.urlopen("http://127.0.0.1:8766/api/queue", timeout=10))
    return j, q


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--stop-at", default="16:30")
    o = a.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    sh, sm = map(int, o.stop_at.split(":"))
    for name, wf, frames, seed, extra in RUNS:
        if any(json.loads(x).get("state") == "done" and json.loads(x)["name"].startswith("sb_voll_") and "hoch" not in json.loads(x)["name"] and json.loads(x)["name"] > "sb_voll_0"
               for x in (out / "studio_batch.jsonl").read_text("utf-8").splitlines()[-3:] if x.strip()) and RUNS_STOP_ON_SUCCESS:
            print("Erfolg, Reihe beendet", flush=True)
            break
        if (datetime.now().hour, datetime.now().minute) >= (sh, sm):
            print("Stoppzeit erreicht", flush=True)
            break
        restart_comfy()
        t0 = time.time()
        r = subprocess.run([sys.executable, str(ROOT / "scripts/park_video_job.py"), wf, str(frames), name, "run", str(seed), *extra], capture_output=True, text=True)
        rec = {"name": name, "workflow": wf, "frames": frames, "seed": seed, "extra": extra, "submit": r.stdout.strip()[:120]}
        time.sleep(20)
        while True:
            try:
                j, q = state()
                if j.get("state") != "running" and not q["queued"]:
                    break
            except Exception:
                pass
            time.sleep(15)
        rec["state"] = j.get("state")
        rec["error"] = str(j.get("error"))[:200] if j.get("error") else None
        rec["seconds"] = round(time.time() - t0)
        files = sorted(DATA.glob(f"*/{name}_v01.mp4"))
        if files:
            rec["file"] = str(files[-1])
            rec["mean"], rec["max"] = score(str(files[-1]))
        rec["time"] = datetime.now().strftime("%H:%M:%S")
        with open(out / "studio_batch.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(rec, flush=True)
    print("FERTIG", flush=True)


if __name__ == "__main__":
    main()
