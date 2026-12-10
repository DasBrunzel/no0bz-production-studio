"""Testlauf fuer qwen.segment_clean.1 (Schrift entfernen/ersetzen) direkt gegen ComfyUI, mit waehlbarer SAM3-Schwelle.

Speichert Composite, Rohbild und Maske je Lauf in einen Ausgabeordner (nichts wird ueberschrieben). Beispiel:
  .venv/bin/python scripts/segment_clean_test.py BILD.png --segment sign --threshold 0.3 0.2 --out Bilder/Data/orte_text_test/sam3_schwelle
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402
from no0bz_production_studio.qc.checks import sam3_mask_prompt, text_clean_prompt  # noqa: E402
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--segment", default="sign")
    ap.add_argument("--text", default="")
    ap.add_argument("--threshold", type=float, nargs="+", default=[0.5])
    ap.add_argument("--max-objects", type=int, default=8)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    client = ComfyClient(load_settings().comfy_url)
    spec = WorkflowRegistry(ROOT / "workflows").get("qwen.segment_clean.1")
    up = client.upload_image(a.image)
    for th in a.threshold:
        values = {"PROMPT": text_clean_prompt(a.segment, a.text), "SEED": a.seed, "REF1": up, "SEGMENT": sam3_mask_prompt(a.segment, a.max_objects), "THRESHOLD": th}
        t0 = time.time()
        images = client.wait(client.queue(spec.render(values)))
        tag = f"{Path(a.image).stem}_{a.segment.replace(' ', '-').replace(',', '+')}_n{a.max_objects}_t{th:g}_s{a.seed}"
        for im in images:
            kind = next((k for k in ("composite", "rawedit", "mask") if k in im.get("filename", "")), "bild")
            dst = out / f"{tag}_{kind}.png"
            n = 1
            while dst.exists():
                n += 1
                dst = out / f"{tag}_{kind}_{n}.png"
            dst.write_bytes(client.fetch_image(im))
        print(f"{tag}: {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
