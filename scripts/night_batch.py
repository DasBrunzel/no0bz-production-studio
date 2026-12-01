"""Nacht-Testlauf: eine feste, endliche Liste von Testauftraegen (SFW) ueber alle vorhandenen Workflows, bis zu einer Uhrzeit.

Keine Schleife ohne Ende: die Liste ist fest, jeder Auftrag laeuft hoechstens einmal, kein Auftrag wird nach der Frist gestartet.
Ergebnisse (Bilder + Sidecar) landen in <data_dir>/nachttest/, das Protokoll in <data_dir>/nachttest/protokoll_<datum>.jsonl und die
Uebersicht (ohne Bewertung) in <data_dir>/nachttest/UEBERSICHT_<datum>.md. Bilder werden NICHT bewertet oder freigegeben.
Stop vorzeitig: Datei <data_dir>/nachttest/STOP anlegen. ComfyUI wird nie gestartet oder beendet; ist es nicht erreichbar, endet der Lauf.
Aufruf: PYTHONPATH=src .venv/bin/python scripts/night_batch.py --until 07:00 [--dry-run]
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.config import load_settings  # noqa: E402

R = ROOT / "Bilder"
K, J = R / "ref/Kade-Vance", R / "ref/Jessy-Fraser"
REFS = {
    "KP": ("character", K / "KADE_portrait.png", "kade"), "KG": ("character", K / "KADE_ganzkoerper.png", "kade"),
    "JP": ("character", J / "JESSY_portrait.png", "jessy"), "JG": ("character", J / "JESSY_ganzkoerper.png", "jessy"),
    "CLUB": ("location", R / "orte/flux2_klein_9b/orte-flux2_9b_clubbuehne_v01.png", "club stage"),
    "PROBE": ("location", R / "orte/flux2_klein_9b/orte-flux2_9b_probenraum_v01.png", "rehearsal room"),
    "KITCHEN": ("location", R / "orte/flux2_klein_9b/orte-flux2_9b_kueche_v01.png", "kitchen"),
    "RIG": ("object", R / "requsiten/Aleksi-Niemi/RIG_aleksi.png", "dj rig"),
    "KP2": ("character", K / "KADE_portrait_ohne_brille.png", "kade without glasses"),
    # frueher erzeugte Modelltest-Bilder als Quellen fuer Refine/Edit
    "SW1": ("location", R / "Data/modelltest/2026-11-30/charswap_v1_v01.png", "source"),
    "SW2": ("location", R / "Data/modelltest/2026-11-30/krea2_idedit_v01.png", "source"),
    "SW3": ("location", R / "Data/modelltest/2026-12-01/w4a8_5refs_v01.png", "source"),
}
EST = {"flux2.text_to_image": 70, "flux2_9b.text_to_image": 160, "flux2": 100, "flux2_9b": 170, "qwen": 220, "h3image.multiref": 330,
       "h3image.w4a8": 340, "h3image.charswap": 200, "krea2": 200, "qwen.camera_angle": 170, "flux2.refine": 170, "qwen.edit": 220, "qwen.segment": 260}
ENGINE = lambda wf: wf.split(".")[0]


def est(wf):
    for k in sorted(EST, key=len, reverse=True):
        if wf.startswith(k):
            return EST[k]
    return 300


def lab(wf, n):
    return f"<Picture {n}>" if wf.startswith("h3image") else f"image {n}"


def jobs():
    """Runden: 1 = jede Zelle einmal, 2 = zweiter Seed, 3 = Hochformat/weitere Szenen. Innerhalb einer Runde nach Workflow sortiert."""
    out = []

    def add(rnd, wf, name, scene, refs, fmt="16:9", seed=1001, raw=False, extra=()):
        out.append(dict(round=rnd, wf=wf, name=name, scene=scene, refs=refs, fmt=fmt, seed=seed, raw=raw, extra=list(extra)))
    for rnd, seed in ((1, 1001), (2, 1002), (4, 1004), (5, 1005)):
        for wf in ("flux2.text_to_image", "flux2_9b.text_to_image"):
            add(rnd, wf, "txt_probenraum", "A narrow rehearsal room with egg-crate foam on the walls, a worn guitar amp and a drum kit, one bare ceiling lamp, nobody in the room.", [], seed=seed)
            add(rnd, wf, "txt_dachterrasse", "A rooftop terrace in the evening with string lights, plastic chairs and a view over a small town, nobody there.", [], seed=seed)
            add(rnd, wf, "txt_bass", "A battered black five-string bass guitar leaning on an amp in a small club backstage room.", [], seed=seed)
        for wf in ("qwen.multiref.1", "flux2.multiref.1", "flux2_9b.multiref.1", "h3image.multiref.1"):
            add(rnd, wf, "r1_kade_bar", "The man from {1} sits on a bar stool in a dim bar, holding a glass of water and looking at the camera.", ["KP"], seed=seed)
            add(rnd, wf, "r1_jessy_kueche", "The woman from {1} laughs while leaning on a kitchen counter in the morning.", ["JP"], seed=seed)
        for wf in ("qwen.multiref.2", "flux2.multiref.2", "flux2_9b.multiref.2", "h3image.multiref.2"):
            add(rnd, wf, "r2_paar_strasse", "The man from {1} and the woman from {2} stand side by side on a sidewalk in daylight, talking to each other.", ["KP", "JP"], seed=seed)
        for wf in ("qwen.multiref.3", "flux2.multiref.3", "flux2_9b.multiref.3", "h3image.multiref.3"):
            add(rnd, wf, "r3_probenraum", "In the location from {1} the man from {2} sits on an amplifier and the woman from {3} stands at a microphone stand. Both look at the camera.", ["PROBE", "KP", "JP"], seed=seed)
        for wf in ("flux2.multiref.4", "flux2_9b.multiref.4", "h3image.multiref.4"):
            add(rnd, wf, "r4_club", "On the stage of the location from {1} the man from {2} stands on the left and the woman from {3} on the right, both facing the camera. The device from {4} stands on a table in the middle.", ["CLUB", "KP", "JP", "RIG"], seed=seed)
        for wf in ("krea2.identity_edit.2", "h3image.charswap.2"):
            # Szene = Bild 1, Person/Charakter = Bild 2; Rohprompt
            for nm, sc, pe in (("swap_jessy_zu_kade", "JG", "KP"), ("swap_kade_zu_jessy", "KG", "JP")):
                txt = ("Replace the woman in {1} with this person. Keep her pose, framing and the background." if sc == "JG"
                       else "Replace the man in {1} with this person. Keep his pose, framing and the background.")
                if wf.startswith("h3"):
                    txt = ("Replace the woman in {1} with the character from {2}. Keep her position, pose and framing. Preserve the background. Carry over the reference character's face, costume and materials."
                           if sc == "JG" else "Replace the man in {1} with the character from {2}. Keep his position, pose and framing. Preserve the background. Carry over the reference character's face, costume and materials.")
                add(rnd, wf, nm, txt, [sc, pe], fmt="3:4", seed=seed, raw=True)
    # Runde 6/7: Low-VRAM-H3 mit 5 Referenzen (+Fast-LoRA), Refine, Edit, Segment-Swap, weitere Texte und Formate
    for seed in (1001, 1002):
        for wf in ("h3image.w4a8.5", "h3image.w4a8fast.5"):
            add(6, wf, "r5_club", "<Picture 1> is the location: the club stage. The man from <Picture 2> stands on the left of the stage and the woman from <Picture 3> stands on the right, both facing the camera. The device from <Picture 4> stands in the middle on a table. <Picture 5> shows the same man without glasses, who stands behind the table. Keep every person's face and outfit as in their reference.",
                ["CLUB", "KP", "JP", "RIG", "KP2"], seed=seed, raw=True)
    for src in ("SW1", "SW2", "SW3"):
        for dn in (0.2, 0.4):
            add(6, "flux2.refine", f"refine_{src}_d{int(dn*10)}", "Refine details, keep the image identical.", [src], fmt="16:9", seed=1006, raw=True, extra=["--var", f"DENOISE={dn}"])
    add(7, "qwen.edit.keep_size.2", "edit_kade_in_club", "Place the man from image 1 into the location from image 2. Keep his pose, face and outfit.", ["KG", "CLUB"], fmt="3:4", seed=1007)
    add(7, "qwen.edit.keep_size.2", "edit_jessy_in_kueche", "Place the woman from image 1 into the location from image 2. Keep her pose, face and outfit.", ["JG", "KITCHEN"], fmt="3:4", seed=1007)
    add(7, "qwen.segment_swap", "seg_person_swap", "The man from image 2 replaces the person. Keep the background.", ["JG", "KG"], fmt="3:4", seed=1007, extra=["--var", "SEGMENT=woman"])
    for rnd, seed in ((7, 1008), (7, 1009)):
        for wf in ("flux2.text_to_image", "flux2_9b.text_to_image"):
            add(rnd, wf, "txt_kueche_1x1", "A small apartment kitchen in the morning, a coffee pot on the stove, a window with a curtain, nobody there.", [], fmt="1:1", seed=seed)
            add(rnd, wf, "txt_buehne_21x9", "An empty small club stage with a drum kit, two microphone stands and a brick wall behind it, nobody there.", [], fmt="21:9", seed=seed)
            add(rnd, wf, "txt_gitarre_4x3", "A worn acoustic guitar on a wooden chair in front of a plain wall, soft daylight from a window.", [], fmt="4:3", seed=seed)
    # Runde 3: Hochformat, Ganzkoerper, Kamerawinkel, Refinement
    for wf in ("qwen.multiref.2", "flux2_9b.multiref.2", "h3image.multiref.2"):
        add(3, wf, "r2_ganzkoerper_hoch", "The man from {1} and the woman from {2} stand side by side in front of a plain grey wall, full body visible, both facing the camera.", ["KG", "JG"], fmt="9:16", seed=1003)
    for wf in ("flux2_9b.multiref.2", "flux2.multiref.2"):
        add(3, wf, "r2_kueche_hoch", "The woman from {1} stands in the kitchen from {2}, drinking coffee and looking out of the window.", ["JP", "KITCHEN"], fmt="9:16", seed=1003)
    for wf in ("flux2.text_to_image", "flux2_9b.text_to_image"):
        add(3, wf, "txt_dachterrasse_hoch", "A rooftop terrace in the evening with string lights, plastic chairs and a view over a small town, nobody there.", [], fmt="9:16", seed=1003)
    for az, el, di in (("front view", "eye-level shot", "close-up"), ("front view", "eye-level shot", "wide shot"), ("left side view", "eye-level shot", "medium shot"),
                       ("back view", "eye-level shot", "medium shot"), ("front view", "low-angle shot", "medium shot"), ("front view", "high-angle shot", "medium shot")):
        add(3, "qwen.camera_angle", f"cam_{az.split()[0]}_{el.split('-')[0]}_{di.split()[0]}", f"<sks> {az} {el} {di}", ["KG"], fmt="3:4", seed=1003, raw=True)
    return out


def comfy_ok(url):
    try:
        urllib.request.urlopen(url + "/system_stats", timeout=5).read()
        return True
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", default="07:00")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--project", default="nachttest")
    a = ap.parse_args()
    s = load_settings()
    hh, mm = map(int, a.until.split(":"))
    now = datetime.now()
    deadline = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if deadline <= now:
        deadline += timedelta(days=1)
    plan = sorted(jobs(), key=lambda j: (j["round"], ENGINE(j["wf"]) != "krea2", j["wf"], j["name"]))
    # innerhalb der Runde zuerst die Workflows nach Engine gruppieren (Modellwechsel vermeiden)
    plan.sort(key=lambda j: (j["round"], ENGINE(j["wf"]), j["wf"], j["name"]))
    outdir = Path(s.data_dir) / a.project
    outdir.mkdir(parents=True, exist_ok=True)
    day = now.strftime("%Y-%m-%d")
    log, summary = outdir / f"protokoll_{day}.jsonl", outdir / f"UEBERSICHT_{day}.md"
    print(f"{len(plan)} Auftraege geplant, Frist {deadline:%H:%M}, geschaetzt {sum(est(j['wf']) for j in plan) // 60} min")
    if a.dry_run:
        for j in plan:
            print(j["round"], j["wf"], j["name"], j["fmt"], j["refs"])
        return
    done, skipped = 0, 0
    already = set()
    if log.exists():  # schon erfolgreich gelaufene Auftraege nicht wiederholen (Neustart nach Ergaenzung der Liste)
        for l in log.read_text("utf-8").splitlines():
            r = json.loads(l)
            if r["ok"]:
                already.add((r["workflow"], r["name"], r["seed"], r["fmt"]))
    plan = [j for j in plan if (j["wf"], j["name"], j["seed"], j["fmt"]) not in already]
    print(f"{len(plan)} Auftraege uebrig nach Abzug der schon erledigten")
    for j in plan:
        if (outdir / "STOP").exists():
            print("STOP-Datei gefunden, Ende.")
            break
        if datetime.now() + timedelta(seconds=est(j["wf"])) > deadline:
            skipped += 1
            continue
        if not comfy_ok(s.comfy_url):
            print("ComfyUI nicht erreichbar, Ende (wird nicht automatisch gestartet).")
            break
        scene = j["scene"]
        for n in range(1, 6):
            scene = scene.replace("{%d}" % n, lab(j["wf"], n))
        cmd = [sys.executable, "-m", "no0bz_production_studio.cli", "generate", scene, "--engine", ENGINE(j["wf"]) if ENGINE(j["wf"]) in ("qwen", "flux2", "flux2_9b", "h3image", "krea2") else "qwen",
               "--workflow", j["wf"], "--format", j["fmt"], "--seed", str(j["seed"]), "--project", a.project, "--name", f"r{j['round']}_{j['name']}__{j['wf'].replace('.', '-')}"]
        if j["raw"]:
            cmd.append("--raw-prompt")
        cmd += j["extra"]
        for k in j["refs"]:
            role, path, nm = REFS[k]
            cmd += ["--ref", f"{role}:{path}:{nm}"]
        t0 = time.time()
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=1500, env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")}, cwd=ROOT)
            ok = p.returncode == 0
            res = [l[3:].split(" (Seed")[0] for l in p.stdout.splitlines() if l.startswith("OK ")]
            err = None if ok else (p.stderr.strip().splitlines() or p.stdout.strip().splitlines() or ["?"])[-1][:600]
        except subprocess.TimeoutExpired:
            ok, res, err = False, [], "Zeitueberschreitung (25 min)"
        rec = dict(ts=datetime.now().isoformat(timespec="seconds"), round=j["round"], workflow=j["wf"], name=j["name"], fmt=j["fmt"], seed=j["seed"],
                   refs=j["refs"], ok=ok, seconds=round(time.time() - t0), results=res, error=err)
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        done += 1
        print(f"[{datetime.now():%H:%M}] {'OK ' if ok else 'ERR'} {j['wf']} {j['name']} {rec['seconds']}s {err or ''}", flush=True)
    rows = [json.loads(l) for l in log.read_text("utf-8").splitlines()] if log.exists() else []
    lines = [f"# Nachttest {day}", "", f"Lauf bis {a.until}; {len(rows)} Auftraege protokolliert, {skipped} wegen der Frist nicht gestartet. **Keine Bewertung**; Bilder sind nicht geprueft.", "",
             "| Runde | Workflow | Test | Format | Sekunden | Status | Datei |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['round']} | {r['workflow']} | {r['name']} | {r['fmt']} | {r['seconds']} | {'ok' if r['ok'] else 'Fehler: ' + (r['error'] or '')[:80]} | {Path(r['results'][0]).name if r['results'] else ''} |")
    summary.write_text("\n".join(lines) + "\n", "utf-8")
    print("Fertig:", summary)


if __name__ == "__main__":
    main()
