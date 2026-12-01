"""LTX-2.3-Upscaler-Test (Schritt 2 des Civitai-Workflows "MiniMax H3 Ref2VA ... LTX 2.3 Upscaler"): ein fertiger Clip wird mit dem
LTX-2.3-Distilled-Modell latent 2x hochskaliert und in 3 Schritten (Denoise 0,3) neu gezeichnet; Ton bleibt unveraendert.
Aufruf: PYTHONPATH=src python scripts/ltx_refine_test.py --video CLIP.mp4 --out DIR [--prompt-file DATEI] [--guide BILD] [--denoise 0.3] [--steps 3] [--name x]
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


def build(video, prompt, guide, denoise, steps, strength, seed, tiled):
    g = {"1": {"class_type": "UNETLoader", "inputs": {"unet_name": "LTX2.3/ltx-2.3-22b-distilled-1.1_transformer_only_int8_convrot.safetensors", "weight_dtype": "default"}},
         "2": {"class_type": "DualCLIPLoader", "inputs": {"clip_name1": "gemma_3_12B_it_fp8_scaled.safetensors", "clip_name2": "ltx-2.3_text_projection_bf16.safetensors", "type": "ltxv", "device": "default"}},
         "3": {"class_type": "VAELoader", "inputs": {"vae_name": "LTX23_video_vae_bf16.safetensors"}},
         "4": {"class_type": "VAELoader", "inputs": {"vae_name": "LTX23_audio_vae_bf16.safetensors"}},
         "5": {"class_type": "LatentUpscaleModelLoader", "inputs": {"model_name": "ltx-2.3-spatial-upscaler-x2-1.1.safetensors"}},
         "6": {"class_type": "LoadVideo", "inputs": {"file": video}},
         "7": {"class_type": "GetVideoComponents", "inputs": {"video": ["6", 0]}},
         "8": {"class_type": "LTXVAudioVAEEncode", "inputs": {"audio": ["7", 1], "audio_vae": ["4", 0]}},
         "9": {"class_type": "SolidMask", "inputs": {"value": 0.0, "width": 512, "height": 512}},
         "10": {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["8", 0], "mask": ["9", 0]}},
         "11": {"class_type": "VAEEncode", "inputs": {"pixels": ["7", 0], "vae": ["3", 0]}},
         "12": {"class_type": "LTXVLatentUpsampler", "inputs": {"samples": ["11", 0], "upscale_model": ["5", 0], "vae": ["3", 0]}},
         "13": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": "8K Ultra high quality video. " + prompt}},
         "14": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["13", 0]}},
         "15": {"class_type": "LTXVConditioning", "inputs": {"positive": ["13", 0], "negative": ["14", 0], "frame_rate": 24.0}},
         "16": {"class_type": "ImageFromBatch", "inputs": {"image": ["7", 0], "batch_index": 0, "length": 1}}}
    img = ["16", 0]
    if guide:
        g["17"] = {"class_type": "LoadImage", "inputs": {"image": guide}}
        img = ["17", 0]
    g.update({
        "18": {"class_type": "LTXVAddGuide", "inputs": {"positive": ["15", 0], "negative": ["15", 1], "vae": ["3", 0], "latent": ["12", 0], "image": img, "frame_idx": 0, "strength": strength}},
        "19": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["18", 2], "audio_latent": ["10", 0]}},
        "20": {"class_type": "CFGGuider", "inputs": {"model": ["1", 0], "positive": ["18", 0], "negative": ["18", 1], "cfg": 1.0}},
        "21": {"class_type": "BasicScheduler", "inputs": {"model": ["1", 0], "scheduler": "beta", "steps": steps, "denoise": denoise}},
        "22": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "23": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "24": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["23", 0], "guider": ["20", 0], "sampler": ["22", 0], "sigmas": ["21", 0], "latent_image": ["19", 0]}},
        "25": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["24", 0]}},
        "26": {"class_type": "LTXVCropGuides", "inputs": {"positive": ["18", 0], "negative": ["18", 1], "latent": ["25", 0]}},
        "27": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["26", 2], "vae": ["3", 0], "tile_size": tiled, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}},
        "28": {"class_type": "CreateVideo", "inputs": {"images": ["27", 0], "fps": ["7", 2], "audio": ["7", 1]}},
        "29": {"class_type": "SaveVideo", "inputs": {"video": ["28", 0], "filename_prefix": "video/ltx_refine", "format": "auto", "codec": "auto"}}})
    return g


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--video", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--prompt-file", default=None)
    a.add_argument("--prompt", default="")
    a.add_argument("--guide", default=None, help="Leitbild (Standard: erstes Bild des Clips)")
    a.add_argument("--denoise", type=float, default=0.3)
    a.add_argument("--steps", type=int, default=3)
    a.add_argument("--strength", type=float, default=0.8)
    a.add_argument("--seed", type=int, default=7)
    a.add_argument("--tile", type=int, default=512)
    a.add_argument("--name", default="refine")
    o = a.parse_args()
    prompt = Path(o.prompt_file).read_text("utf-8") if o.prompt_file else o.prompt
    c = ComfyClient(load_settings().comfy_url)
    vname = c.upload_image(o.video)
    gname = c.upload_image(o.guide) if o.guide else None
    t0 = time.time()
    pid = c.queue(build(vname, prompt, gname, o.denoise, o.steps, o.strength, o.seed, o.tile))
    files = c.wait(pid, timeout=3600)
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    for f in files:
        dest = out / f"{o.name}.mp4"
        dest.write_bytes(c.fetch_image(f))
        print("OK", dest, f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
