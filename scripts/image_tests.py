"""Bildtests ueber das laufende Studio (Port 8766), unbeaufsichtigt: neue Orte/Requisiten, Mehrpersonen-Szenen im Modellvergleich (Gesichts-QC),
Charakterboegen fuer die fuenf Figuren (Ergebnis bleibt ungeprueft bis zur Freigabe per Klick; der Close-up-Schritt braucht diese Freigabe und folgt nicht).
Ergebnis: OUT/image_tests.jsonl. Aufruf: python scripts/image_tests.py --out DIR [--parts assets scenes sheets] [--stop-at 16:30]"""
import argparse
import json
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from h3_optimize import restart_comfy  # noqa: E402

B = "http://127.0.0.1:8766"
P = {"Lena": "2/Lena-Berger/Lena-Berger_ganzkoerper.png", "Carmen": "2/Carmen-Delgado/Carmen-Delgado_ganzkoerper.png",
     "Marcus": "2/Marcus-Osei/Marcus-Osei_ganzkoerper.png", "Walter": "2/Walter-Brandt/Walter-Brandt_ganzkoerper.png", "Noah": "2/Noah-Becker/Noah-Becker_ganzkoerper.png"}
PARK = "0/Central-Park-NY/orte_central-park_v02.png"
KEYS = {"Lena": "2/Lena-Berger", "Carmen": "2/Carmen-Delgado", "Marcus": "2/Marcus-Osei", "Walter": "2/Walter-Brandt", "Noah": "2/Noah-Becker"}


def call(path, body=None, method="POST"):
    req = urllib.request.Request(B + path, data=json.dumps(body).encode() if body is not None else None, method=method, headers={"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        return {"error": e.read().decode()[:300]}


def idle():
    try:
        j = call("/api/job", method="GET")
        q = call("/api/queue", method="GET")
        return j.get("state") != "running" and not q.get("queued")
    except Exception:
        return False


def wait_idle():
    time.sleep(15)
    while not idle():
        time.sleep(15)


def log(out, rec):
    rec["time"] = datetime.now().strftime("%H:%M:%S")
    with open(out / "image_tests.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(rec, flush=True)


def late(stop):
    return (datetime.now().hour, datetime.now().minute) >= stop


def gen(scene, refs, wf, engine, project, name, module="reference", fmt="3:4", seed=None, count=1, raw=False):
    return call("/api/generate", {"scene": scene, "refs": [{"id": i, "role": "character", "name": n} for n, i in refs], "fmt": fmt, "engine": engine, "workflow_id": wf,
                                  "project": project, "name": name, "count": count, "module": module, "raw_prompt": raw, "seed": seed, "quality": "standard"})


def results_of(project):
    return [r for r in call("/api/results", method="GET") if r["project"] == project]


def part_assets(out):
    orte = ["Central Park in New York at golden hour sunset, long warm shadows on the lawn, skyline glowing in the distance",
            "Central Park in autumn, orange and red leaves on the ground, a wet paved path after rain, soft overcast light",
            "city rooftop terrace at night with warm string lights, wooden deck, plants in large pots and the skyline behind",
            "sunny city plaza with a stone fountain, cobblestones, cafe tables and plane trees"]
    props = ["vintage wooden record player with a spinning black vinyl record", "red and white checkered picnic blanket with a wicker basket and fruit",
             "acoustic guitar with a worn sunburst finish leaning on a stand", "chunky retro boombox with large smooth round speakers and a cassette door, no mesh grille"]
    for i, t in enumerate(orte, 1):
        r = gen(t, [], "flux2_9b.text_to_image", "flux2_9b", "orte", f"neu-ort-{i}", module="locations", fmt="16:9", count=2)
        log(out, {"part": "assets", "kind": "ort", "i": i, "submit": str(r)[:80]})
    for i, t in enumerate(props, 1):
        r = gen(t, [], "flux2_9b.text_to_image", "flux2_9b", "requisiten", f"neu-requisit-{i}", module="props", fmt="1:1", count=2)
        log(out, {"part": "assets", "kind": "requisit", "i": i, "submit": str(r)[:80]})
    wait_idle()


def part_scenes(out, stop):
    sets = {"A_Lena_Carmen": ["Lena", "Carmen"], "B_Lena_Marcus_Walter": ["Lena", "Marcus", "Walter"]}
    engines = [("qwen", "qwen.multiref"), ("flux2_9b", "flux2_9b.multiref"), ("h3image", "h3image.multiref")]
    for sname, people in sets.items():
        refs = [(n, P[n]) for n in people] + [("Central Park", PARK)]
        scene = ("medium shot from the waist up, the people stand close together laughing and looking into the camera, sunny afternoon in the park, "
                 "photo, natural light")
        have = {w["id"] for w in call("/api/workflows", method="GET")}
        for eng, wfbase in engines:
            if f"{wfbase}.{len(refs)}" not in have:
                log(out, {"part": "scenes", "set": sname, "engine": eng, "skipped": f"{wfbase}.{len(refs)} gibt es nicht"})
                continue
            for seed in (7, 8):
                if late(stop):
                    return
                name = f"szene_{sname}_{eng}_s{seed}"
                r = gen(scene, refs, f"{wfbase}.{len(refs)}", eng, "bildtests", name, seed=seed)
                wait_idle()
                res = [x for x in results_of("bildtests") if x["name"].startswith(name)]
                rec = {"part": "scenes", "set": sname, "engine": eng, "seed": seed, "name": name, "error": r.get("error")}
                if res:
                    path = res[0]["path"]
                    rec["path"] = path
                    sims = {}
                    for n in people:
                        q = call("/api/qc", {"path": path, "any_face": True, "ref_ids": [P[n]]})
                        sims[n] = (q.get("references") or [{}])[0].get("similarity") if "error" not in q else q["error"][:60]
                    rec["sims"] = sims
                log(out, rec)


def part_sheets(out, stop):
    for n, key in KEYS.items():
        if late(stop):
            return
        photo = key.split("/")[1] + "_ganzkoerper.png"
        r = call("/api/character/editor/start", {"key": key, "step": "sheet", "photo": photo, "background": "", "details": ""})
        log(out, {"part": "sheets", "person": n, "submit": str(r)[:100]})
        wait_idle()


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--parts", nargs="*", default=["assets", "scenes", "sheets"])
    a.add_argument("--stop-at", default="16:30")
    o = a.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    stop = tuple(map(int, o.stop_at.split(":")))
    for part in o.parts:
        restart_comfy()
        {"assets": lambda: part_assets(out), "scenes": lambda: part_scenes(out, stop), "sheets": lambda: part_sheets(out, stop)}[part]()
    print("FERTIG", flush=True)


if __name__ == "__main__":
    main()
