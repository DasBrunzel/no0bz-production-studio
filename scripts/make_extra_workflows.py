"""Erzeugt zusaetzliche Workflow-Varianten aus den vorhandenen (idempotent) und ergaenzt das Manifest.

- flux2.multiref.4 (Klein 4B, 4 Referenzen; offizielles Maximum von Klein)
- h3image.multiref.5..9 (MiniMax H3 Image; 9 = Obergrenze laut Ideen-Sammlung; auf 8 GB getestet bis 4 Referenzen, mehr = experimentell fuer groessere GPUs)
Neue Varianten tragen "experimental": true und "tested": null, bis sie real getestet wurden.
Aufruf: python scripts/make_extra_workflows.py
"""
import copy
import json
import re
from pathlib import Path

WF = Path(__file__).resolve().parents[1] / "workflows"
PH = re.compile(r'(?<!")\{\{(WIDTH|HEIGHT|SEED)\}\}(?!")')


def load_template(p: Path) -> dict:
    return json.loads(PH.sub(lambda m: f'"@@{m.group(1)}@@"', p.read_text("utf-8")))


def dump_template(w: dict, p: Path) -> None:
    txt = json.dumps(w, indent=1, ensure_ascii=False)
    txt = re.sub(r'"@@(WIDTH|HEIGHT|SEED)@@"', lambda m: "{{" + m.group(1) + "}}", txt)
    p.write_text(txt + "\n", "utf-8")


def flux2_ref4() -> dict:
    w = load_template(WF / "flux2" / "multiref_3.json")
    w["140"] = {"class_type": "LoadImage", "inputs": {"image": "{{REF4}}"}}
    w["141"] = {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": ["140", 0], "upscale_method": "lanczos", "megapixels": 1.0, "resolution_steps": 16}}
    w["142"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["141", 0], "vae": ["3", 0]}}
    w["143"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": ["133", 0], "latent": ["142", 0]}}
    w["144"] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": ["134", 0], "latent": ["142", 0]}}
    w["24"]["inputs"]["positive"], w["24"]["inputs"]["negative"] = ["143", 0], ["144", 0]
    w["27"]["inputs"]["filename_prefix"] = "studio/flux2_multiref_4"
    return w


def h3_refs(n: int) -> dict:
    w = load_template(WF / "h3" / "h3_image_multiref_4.json")
    mp = {5: 0.25, 6: 0.2, 7: 0.17, 8: 0.15, 9: 0.13}[n]  # weniger Pixel je Referenz bei mehr Referenzen
    for node in w.values():
        if node["class_type"] == "ImageScaleToTotalPixels":
            node["inputs"]["megapixels"] = mp
    for k in range(4, n):  # k = 0-basierter Index der neuen Referenz
        base = 100 + k * 3
        w[str(base)] = {"class_type": "LoadImage", "inputs": {"image": "{{REF%d}}" % (k + 1)}}
        w[str(base + 1)] = {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": [str(base), 0], "upscale_method": "area", "megapixels": mp, "resolution_steps": 32}}
        w["40"]["inputs"][f"images.image_{k}"] = [str(base + 1), 0]
    w["44"]["inputs"]["filename_prefix"] = f"studio/h3image_multiref_{n}"
    return w


def main():
    mf = WF / "manifest.json"
    m = json.loads(mf.read_text("utf-8"))
    ids = {w["id"] for w in m["workflows"]}
    by_id = {w["id"]: w for w in m["workflows"]}
    # Mindest-VRAM (Schaetzung) fuer alle bekannten Workflows nachtragen
    for w in m["workflows"]:
        w.setdefault("experimental", False)
        w.setdefault("min_vram_gb", 8)
    new = []
    if "flux2.multiref.4" not in ids:
        dump_template(flux2_ref4(), WF / "flux2" / "multiref_4.json")
        e = copy.deepcopy(by_id["flux2.multiref.3"])
        e.update(id="flux2.multiref.4", file="flux2/multiref_4.json", refs={"min": 4, "max": 4}, tested=None, experimental=True,
                 description="FLUX.2 Klein 4B, 4 Referenzen (Maximum von Klein). Neu, noch nicht getestet.",
                 inputs=e["inputs"] + ["REF4"])
        new.append(e)
    for n in range(5, 10):
        if f"h3image.multiref.{n}" in ids:
            continue
        dump_template(h3_refs(n), WF / "h3" / f"h3_image_multiref_{n}.json")
        e = copy.deepcopy(by_id["h3image.multiref.4"])
        e.update(id=f"h3image.multiref.{n}", file=f"h3/h3_image_multiref_{n}.json", refs={"min": n, "max": n}, tested=None,
                 experimental=True, min_vram_gb=16 if n <= 6 else 24,
                 description=f"MiniMax H3 Image, {n} Referenzen (experimentell, fuer groessere GPUs; auf 8 GB Speicherfehler ab 5). "
                             "Mindest-VRAM ist eine Schaetzung, ungetestet.",
                 inputs=[x for x in e["inputs"] if not x.startswith("REF")] + [f"REF{i}" for i in range(1, n + 1)])
        new.append(e)
    m["workflows"].extend(new)
    mf.write_text(json.dumps(m, indent=1, ensure_ascii=False) + "\n", "utf-8")
    print(f"{len(new)} neue Workflows, Manifest hat {len(m['workflows'])} Eintraege.")


if __name__ == "__main__":
    main()
