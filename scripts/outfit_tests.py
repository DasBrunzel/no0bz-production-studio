"""Outfit-Test ueber das laufende Studio (Port 8766), unbeaufsichtigt: Outfit-Referenzen erzeugen (nur Kleidung, keine Person) und in die Kartei legen
(Kategorie Sonstiges, Gruppe Outfit), dann Personen in diese Kleidung stecken: Qwen, Flux 2 Klein 9B, H3 Image und Qwen 2.1 mit Outfit-Swap-LoRA, je mit Gesichts-QC.
Aufruf: python scripts/outfit_tests.py --out DIR [--parts outfits swaps]"""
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
from image_tests import call, gen, idle, log, wait_idle  # noqa: E402

OUTFITS = {  # Name -> Prompt (nur Kleidung, ohne Person)
    "Outfit-Anzug": "ghost mannequin product photo of an elegant navy blue business suit with a white shirt, burgundy tie and black leather shoes, full outfit, plain light grey background, no person",
    "Outfit-Sommerkleid": "ghost mannequin product photo of a flowing floral summer maxi dress with brown leather sandals, full outfit, plain light grey background, no person",
    "Outfit-Trainingsanzug": "ghost mannequin product photo of a sporty red tracksuit with white stripes and white running shoes, full outfit, plain light grey background, no person",
    "Outfit-Wintermantel": "ghost mannequin product photo of a long beige wool coat over a dark sweater, grey scarf, dark jeans and brown boots, full outfit, plain light grey background, no person",
}
PERSON = {"Lena": "2/Lena-Berger/Lena-Berger_ganzkoerper.png", "Marcus": "2/Marcus-Osei/Marcus-Osei_ganzkoerper.png", "Walter": "2/Walter-Brandt/Walter-Brandt_ganzkoerper.png"}
PAIRS = [("Lena", "Outfit-Sommerkleid"), ("Lena", "Outfit-Trainingsanzug"), ("Marcus", "Outfit-Anzug"), ("Marcus", "Outfit-Wintermantel"), ("Walter", "Outfit-Anzug")]
ENGINES = [("qwen", "qwen.multiref.2", {}), ("flux2_9b", "flux2_9b.multiref.2", {}), ("h3image", "h3image.multiref.2", {}),
           ("qwen21_lora", "qwen21.edit_lora.2", {"loras": [{"file": "qwen-image-2.1-outfit-swap.safetensors", "strength": 1.0}]})]  # seit 2026-12-06 ueber den LoRA-Slot
SCENE = "Change the outfit of the person in the first picture to exactly the outfit shown in the second picture. Keep the face, hair, body shape, pose and background identical. Full body."


def part_outfits(out):
    for name, prompt in OUTFITS.items():
        gen(prompt, [], "flux2_9b.text_to_image", "flux2_9b", "outfits", name, fmt="3:4", count=2, raw=True)
        log(out, {"part": "outfits", "name": name})
    wait_idle()


def part_swaps(out):
    lib = {r["name"] or r["id"]: r["id"] for r in call("/api/refs", method="GET")}
    for person, outfit in PAIRS:
        oid = next((i for n, i in lib.items() if outfit in i or outfit.lower() in n.lower()), None)
        if not oid:
            log(out, {"part": "swaps", "person": person, "outfit": outfit, "error": "Outfit nicht in der Kartei (zuerst auswaehlen und ablegen)"})
            continue
        for eng, wf, vars_ in ENGINES:
            name = f"outfit_{person}_{outfit}_{eng}"
            body = {"scene": SCENE, "refs": [{"id": PERSON[person], "role": "character", "name": person}, {"id": oid, "role": "outfit", "name": outfit}], "fmt": "3:4",
                    "engine": "qwen21" if eng == "qwen21_lora" else eng, "workflow_id": wf, "project": "outfit-tests", "name": name, "count": 1, "module": "reference",
                    "seed": 7, "quality": "standard", "raw_prompt": True, **vars_}
            r = call("/api/generate", body)
            wait_idle()
            res = [x for x in call("/api/results", method="GET") if x["project"] == "outfit-tests" and x["name"].startswith(name)]
            rec = {"part": "swaps", "person": person, "outfit": outfit, "engine": eng, "error": r.get("error")}
            if res:
                rec["path"] = res[0]["path"]
                q = call("/api/qc", {"path": res[0]["path"], "any_face": True, "ref_ids": [PERSON[person]]})
                rec["face"] = q.get("qc_similarity") if "error" not in q else None
            log(out, rec)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--parts", nargs="*", default=["outfits", "swaps"])
    o = a.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    for part in o.parts:
        restart_comfy()
        {"outfits": lambda: part_outfits(out), "swaps": lambda: part_swaps(out)}[part]()
        if part == "outfits":
            print("OUTFITS_FERTIG", flush=True)
            break  # danach waehle ich die Varianten aus und lege sie ab
    print("FERTIG", flush=True)
