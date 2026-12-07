"""Test LTX-2.3 IC-LoRA Ingredients (distilled int8) mit einem Referenzbogen als Standbild-Video.
Schickt den Ablauf direkt an ComfyUI (kein Studio-Workflow). Aufruf:
.venv/bin/python scripts/ltx_ingredients_test.py --sheet BILD --out DIR --prompt-file TXT [--frames 49] [--w 768] [--h 448] [--seed 1] [--strength 1.0]"""
import argparse
import json
import shutil
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio.config import load_settings  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument("--sheet", required=True)
a.add_argument("--out", required=True)
a.add_argument("--prompt-file", required=True)
a.add_argument("--frames", type=int, default=49)
a.add_argument("--w", type=int, default=768)
a.add_argument("--h", type=int, default=448)
a.add_argument("--seed", type=int, default=1)
a.add_argument("--strength", type=float, default=1.0)
a.add_argument("--tag", default="t")
o = a.parse_args()
s = load_settings()
base = s.comfy_url.rstrip("/")
out = Path(o.out)
out.mkdir(parents=True, exist_ok=True)
comfy_dir = Path(s.comfy_dir) if getattr(s, "comfy_dir", None) else None

# Referenzbild als Kopie in ComfyUI/input (Original bleibt unveraendert)
inp = Path.home() / "no0bz-reference-studio-comfyui/ComfyUI/input"
name = f"ltx_ing_{Path(o.sheet).stem}.png"
shutil.copyfile(o.sheet, inp / name)
prompt_text = Path(o.prompt_file).read_text(encoding="utf-8").strip()
NEG = "pc game, console game, video game, cartoon, childish, ugly"
wf = {
    "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "LTX2.3/ltx-2.3-22b-distilled-1.1_transformer_only_int8_convrot.safetensors", "weight_dtype": "default"}},
    "2": {"class_type": "DualCLIPLoader", "inputs": {"clip_name1": "gemma_3_12B_it_fp8_scaled.safetensors", "clip_name2": "ltx-2.3_text_projection_bf16.safetensors", "type": "ltxv", "device": "default"}},
    "3": {"class_type": "VAELoader", "inputs": {"vae_name": "LTX23_video_vae_bf16.safetensors"}},
    "4": {"class_type": "VAELoader", "inputs": {"vae_name": "LTX23_audio_vae_bf16.safetensors"}},
    "5": {"class_type": "LTXICLoRALoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "ltx-2.3-22b-ic-lora-ingredients-0.9.safetensors", "strength_model": o.strength}},
    "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt_text}},
    "7": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": NEG}},
    "8": {"class_type": "LTXVConditioning", "inputs": {"positive": ["6", 0], "negative": ["7", 0], "frame_rate": 24.0}},
    "9": {"class_type": "LoadImage", "inputs": {"image": name}},
    "10": {"class_type": "ResizeImageMaskNode", "inputs": {"input": ["9", 0], "resize_type": "scale dimensions", "resize_type.width": o.w, "resize_type.height": o.h, "resize_type.crop": "disabled", "scale_method": "lanczos"}},
    "11": {"class_type": "RepeatImageBatch", "inputs": {"image": ["10", 0], "amount": o.frames}},
    "12": {"class_type": "EmptyLTXVLatentVideo", "inputs": {"width": o.w, "height": o.h, "length": o.frames, "batch_size": 1}},
    "13": {"class_type": "LTXAddVideoICLoRAGuide", "inputs": {"positive": ["8", 0], "negative": ["8", 1], "vae": ["3", 0], "latent": ["12", 0], "image": ["11", 0],
                                                              "frame_idx": 0, "strength": 1.0, "latent_downscale_factor": ["5", 1], "crop": "disabled",
                                                              "use_tiled_encode": False, "tile_size": 256, "tile_overlap": 64}},
    "14": {"class_type": "LTXVEmptyLatentAudio", "inputs": {"frames_number": o.frames, "frame_rate": 24, "batch_size": 1, "audio_vae": ["4", 0]}},
    "15": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["13", 2], "audio_latent": ["14", 0]}},
    "16": {"class_type": "CFGGuider", "inputs": {"model": ["5", 0], "positive": ["13", 0], "negative": ["13", 1], "cfg": 1.0}},
    "17": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler_ancestral_cfg_pp"}},
    "18": {"class_type": "ManualSigmas", "inputs": {"sigmas": "1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0"}},
    "19": {"class_type": "RandomNoise", "inputs": {"noise_seed": o.seed}},
    "20": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["19", 0], "guider": ["16", 0], "sampler": ["17", 0], "sigmas": ["18", 0], "latent_image": ["15", 0]}},
    "21": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["20", 0]}},
    "22": {"class_type": "LTXVCropGuides", "inputs": {"positive": ["13", 0], "negative": ["13", 1], "latent": ["21", 0]}},
    "23": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["22", 2], "vae": ["3", 0], "tile_size": 512, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}},
    "24": {"class_type": "LTXVAudioVAEDecode", "inputs": {"samples": ["21", 1], "audio_vae": ["4", 0]}},
    "25": {"class_type": "CreateVideo", "inputs": {"images": ["23", 0], "fps": 24, "audio": ["24", 0]}},
    "26": {"class_type": "SaveVideo", "inputs": {"video": ["25", 0], "filename_prefix": f"studio/ltx_ingredients_{o.tag}", "format": "auto", "codec": "auto"}},
}
(out / f"workflow_{o.tag}.json").write_text(json.dumps(wf, indent=1), encoding="utf-8")
req = urllib.request.Request(base + "/prompt", data=json.dumps({"prompt": wf}).encode(), headers={"Content-Type": "application/json"})
try:
    pid = json.load(urllib.request.urlopen(req))["prompt_id"]
except urllib.error.HTTPError as e:
    print("FEHLER", e.read().decode()[:3000])
    sys.exit(1)
t0 = time.time()
while True:
    h = json.load(urllib.request.urlopen(f"{base}/history/{pid}"))
    if pid in h:
        break
    time.sleep(3)
    if time.time() - t0 > 1500:
        print("Zeitlimit")
        sys.exit(2)
r = h[pid]
print("Status:", r["status"]["status_str"], f"{time.time() - t0:.0f} s")
for m in r["status"].get("messages", []):
    if m[0] == "execution_error":
        print(json.dumps(m[1], indent=1)[:2500])
print(json.dumps(r.get("outputs", {}), indent=1)[:800])
