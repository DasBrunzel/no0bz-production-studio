"""Ref2Video-Test: ein kurzer Clip aus mehreren Referenzbildern (MiniMax H3 Ref2VA), direkt ueber die ComfyUI-HTTP-API.

Testwerkzeug, kein Studio-Workflow (das Studio kann noch keine Videoergebnisse ablegen). Ohne Ton (kein Audio-VAE), optional mit Turbo-LoRA (4 Schritte).
Aufruf: PYTHONPATH=src .venv/bin/python scripts/r2v_test.py --out DIR --prompt TEXT --ref BILD [--ref BILD ...] [--w 640 --h 352 --length 22 --steps 20 --turbo]
Laenge = Bildzahl, muss 17*k+5 sein (5, 22, 39, 56 ...), 24 Bilder je Sekunde.
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402


def build(names, prompt, w, h, length, steps, seed, turbo, refsize, lora=None, sound=False, audio_ref=None, audio_secs=0.0):
    g = {"1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
         "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_int8_convrot.safetensors", "type": "minimax", "device": "default"}},
         "3": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}}}
    node = {"clip": ["2", 0], "vae": ["3", 0], "prompt": prompt, "width": w, "height": h, "length": length, "ref_image_size": refsize}
    if sound:
        g["4"] = {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}}
        node["audio_vae"] = ["4", 0]
    for i, n in enumerate(names):
        g[str(20 + i)] = {"class_type": "LoadImage", "inputs": {"image": n}}
        node[f"ref_images.ref_image_{i}"] = [str(20 + i), 0]
    if audio_ref:
        g["40"] = {"class_type": "LoadAudio", "inputs": {"audio": audio_ref}}
        src = ["40", 0]
        if audio_secs:
            g["41"] = {"class_type": "TrimAudioDuration", "inputs": {"audio": ["40", 0], "start_index": 0.0, "duration": audio_secs}}
            src = ["41", 0]
        node["ref_audios.ref_audio_0"] = src
    g["5"] = {"class_type": "MiniMaxH3ReferenceToVideo", "inputs": node}
    model = ["1", 0]
    if turbo:
        g["30"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": lora or "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors", "strength_model": 1.0}}
        model = ["30", 0]
    g.update({
        "6": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "7": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "res_multistep" if not turbo else "er_sde"}},
        "8": {"class_type": "BasicScheduler", "inputs": {"model": model, "scheduler": "simple" if not turbo else "beta", "steps": steps, "denoise": 1.0}},
        "9": {"class_type": "BasicGuider", "inputs": {"model": model, "conditioning": ["5", 0]}},
        "10": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["6", 0], "guider": ["9", 0], "sampler": ["7", 0], "sigmas": ["8", 0], "latent_image": ["5", 1]}},
        "11": {"class_type": "VAEDecode", "inputs": {"samples": ["10", 0], "vae": ["3", 0]}},
        "12": {"class_type": "CreateVideo", "inputs": {"images": ["11", 0], "fps": 24}},
        "13": {"class_type": "SaveVideo", "inputs": {"video": ["12", 0], "filename_prefix": "video/studio_r2v", "format": "auto", "codec": "auto"}}})
    if sound:
        g["14"] = {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["10", 0], "vae": ["4", 0]}}
        g["12"]["inputs"]["audio"] = ["14", 0]
    return g


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--prompt", default="")
    a.add_argument("--ref", action="append", required=True)
    a.add_argument("--w", type=int, default=640)
    a.add_argument("--h", type=int, default=352)
    a.add_argument("--length", type=int, default=22)
    a.add_argument("--steps", type=int, default=20)
    a.add_argument("--seed", type=int, default=7)
    a.add_argument("--turbo", action="store_true")
    a.add_argument("--lora", default=None, help="LoRA-Datei (Standard: Turbo v0.1), nur mit --turbo")
    a.add_argument("--sound", action="store_true", help="Ton aus dem Audio-VAE dekodieren und in den Clip schreiben")
    a.add_argument("--audio-ref", default=None, help="Audio-Referenz (<Audio 1>, z. B. Musik) fuer den Ton")
    a.add_argument("--audio-secs", type=float, default=0.0, help="Audio-Referenz auf diese Laenge kuerzen")
    a.add_argument("--prompt-file", default=None)
    a.add_argument("--refsize", default="match")
    a.add_argument("--name", default="clip")
    o = a.parse_args()
    if (o.length - 5) % 17:
        sys.exit("Laenge muss 17*k+5 sein (5, 22, 39, 56 ...)")
    c = ComfyClient(load_settings().comfy_url)
    names = [c.upload_image(p) for p in o.ref]
    aname = c.upload_image(o.audio_ref) if o.audio_ref else None
    if o.prompt_file:
        o.prompt = Path(o.prompt_file).read_text("utf-8")
    t0 = time.time()
    pid = c.queue(build(names, o.prompt, o.w, o.h, o.length, o.steps, o.seed, o.turbo, o.refsize, o.lora, o.sound, aname, o.audio_secs))
    files = c.wait(pid, timeout=3600)
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    for f in files:
        dest = out / f"{o.name}_{Path(f['filename']).suffix.lstrip('.') or 'bin'}".replace("_mp4", ".mp4")
        dest.write_bytes(c.fetch_image(f))
        print("OK", dest, f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
