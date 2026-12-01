"""Nachbearbeitung eines fertigen Clips (Schritt 3/4 des Civitai-Workflows): RIFE-Interpolation und/oder NVIDIA RTX Video Super Resolution.
Aufruf: PYTHONPATH=src python scripts/video_post_test.py --video CLIP.mp4 --out DIR --mode rife|vsr [--mult 2] [--scale 2.0] [--quality ULTRA] [--name x]
Testwerkzeug direkt ueber die ComfyUI-HTTP-API (kein Studio-Workflow).
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402


def build(video, mode, mult, scale, quality, fps_base=24.0):
    g = {"1": {"class_type": "LoadVideo", "inputs": {"file": video}},
         "2": {"class_type": "GetVideoComponents", "inputs": {"video": ["1", 0]}}}
    fps = ["2", 2]
    if mode == "rife":
        g["3"] = {"class_type": "RIFE VFI", "inputs": {"ckpt_name": "rife49.pth", "frames": ["2", 0], "clear_cache_after_n_frames": 10, "multiplier": mult,
                                                        "fast_mode": True, "ensemble": True, "scale_factor": 1.0, "dtype": "bfloat16", "torch_compile": False, "batch_size": 1}}
        g["4"] = {"class_type": "ComfyMathExpression", "inputs": {"expression": f"a*{mult}", "values.a": ["2", 2]}}
        fps = ["4", 0]
    else:
        g["3"] = {"class_type": "RTXVideoSuperResolution", "inputs": {"images": ["2", 0], "resize_type": "scale by multiplier", "resize_type.scale": scale,
                                                                        "quality": quality, "strength": 1.0, "image_encoding": "8-bit RGB"}}
    g["5"] = {"class_type": "CreateVideo", "inputs": {"images": ["3", 0], "fps": fps, "audio": ["2", 1]}}
    g["6"] = {"class_type": "SaveVideo", "inputs": {"video": ["5", 0], "filename_prefix": "video/post_" + mode, "format": "auto", "codec": "auto"}}
    return g


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--video", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--mode", choices=["rife", "vsr"], required=True)
    a.add_argument("--mult", type=int, default=2)
    a.add_argument("--scale", type=float, default=2.0)
    a.add_argument("--quality", default="ULTRA")
    a.add_argument("--name", default="post")
    o = a.parse_args()
    c = ComfyClient(load_settings().comfy_url)
    vname = c.upload_image(o.video)
    t0 = time.time()
    files = c.wait(c.queue(build(vname, o.mode, o.mult, o.scale, o.quality)), timeout=3600)
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    for f in files[-1:]:
        dest = out / f"{o.name}.mp4"
        dest.write_bytes(c.fetch_image(f))
        print("OK", dest, f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
