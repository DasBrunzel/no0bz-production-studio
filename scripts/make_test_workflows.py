"""Erzeugt die Workflows der Testreihe vom 2026-12-01 (Qwen Image 2.1 Person-Swap, Krea-2-Gewichtsslider, Klein-9B-Stil-LoRA).

Nachgebaut aus den AusBoss-Workflows (nur die Rechenkette, ohne die AusBoss-Hilfsknoten) bzw. aus vorhandenen Studio-Workflows.
Aufruf: python scripts/make_test_workflows.py   (schreibt workflows/<ordner>/*.json und ergaenzt workflows/manifest.json)
"""
import json
import re
from pathlib import Path

WF = Path(__file__).resolve().parents[1] / "workflows"
LORA_W = "Krea2Weight_v3.safetensors"


H3_MAX_REFS = 9  # Maximum des H3-Knotens; 9 Referenzbilder getestet (docs/knowledge/modelltests.md); Varianten ohne Audio nur bis 5


def dump(path, wf):
    s = json.dumps(wf, indent=1)
    for k in ("WIDTH", "HEIGHT", "SEED", "STRENGTH", "SHEET_W", "SHEET_H", "STEPS", "SCENE_MP", "AUDIO_SECS", "VID_W", "VID_H", "FRAMES"):
        s = s.replace(f'"{{{{{k}}}}}"', f"{{{{{k}}}}}")
    (WF / path).parent.mkdir(exist_ok=True)
    (WF / path).write_text(s, "utf-8")


def qwen21():
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "qwen_image_2.1_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_8b_int8_convrot.safetensors", "type": "qwen_image", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"}},
        "4": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "bfs_body_swap_v1.0_qwen_2.1.safetensors", "strength_model": 1.0}},
        "5": {"class_type": "QwenImage21Cache", "inputs": {"model": ["4", 0], "device": "auto", "dtype": "default"}},
        "6": {"class_type": "LoadImage", "inputs": {"image": "{{REF1}}"}},
        "7": {"class_type": "LoadImage", "inputs": {"image": "{{REF2}}"}},
        "8": {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": ["6", 0], "upscale_method": "lanczos", "megapixels": "{{SCENE_MP}}", "resolution_steps": 32}},
        "9": {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": ["7", 0], "upscale_method": "lanczos", "megapixels": 0.59, "resolution_steps": 32}},
        "10": {"class_type": "TextEncodeQwenImage21", "inputs": {"clip": ["2", 0], "prompt": "{{PROMPT}}", "negative_prompt": "", "resolution": 0, "vae": ["3", 0],
                                                                    "images.image_1": ["8", 0], "images.image_2": ["9", 0]}},
        "11": {"class_type": "KSampler", "inputs": {"model": ["5", 0], "seed": "{{SEED}}", "steps": 25, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple",
                                                    "positive": ["10", 0], "negative": ["10", 1], "latent_image": ["10", 2], "denoise": 1.0}},
        "12": {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["3", 0]}},
        "13": {"class_type": "SplitImageWithAlpha", "inputs": {"image": ["12", 0]}},
        "14": {"class_type": "SaveImage", "inputs": {"images": ["13", 0], "filename_prefix": "studio/qwen21_person_swap"}},
    }


def qwen21_edit(n_refs):
    wf = qwen21()
    wf["4"]["inputs"]["lora_name"] = "{{LORA}}"
    wf["4"]["inputs"]["strength_model"] = "{{STRENGTH}}"
    wf["14"]["inputs"]["filename_prefix"] = f"studio/qwen21_edit_lora_{n_refs}"
    if n_refs == 1:
        for k in ("7", "9"):
            del wf[k]
        del wf["10"]["inputs"]["images.image_2"]
    return wf


def h3_closeups():
    wf = h3_sheet()
    wf["5"]["inputs"].update({"ref_images.ref_image_1": ["14", 0]})
    wf["14"] = {"class_type": "LoadImage", "inputs": {"image": "{{REF2}}"}}
    wf["13"]["inputs"]["filename_prefix"] = "studio/h3_charsheet_closeups"
    return wf


def klein9b_lora_t2i():
    s = (WF / "flux2/9b_text_to_image.json").read_text("utf-8")
    s = s.replace("CIV_RealSkin__RealSkin.safetensors", "{{LORA}}").replace('"strength_model": 0.7', '"strength_model": {{STRENGTH}}', 1)
    s = s.replace('"strength_model": 0.7', '"strength_model": 0.0').replace("ref_studio/flux2_9b_t2i", "studio/flux2_9b_lora_t2i")
    return s


def seedvr2():
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "seedvr2_3b_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "VAELoader", "inputs": {"vae_name": "seedvr2_ema_vae_fp16.safetensors"}},
        "3": {"class_type": "LoadImage", "inputs": {"image": "{{REF1}}"}},
        "4": {"class_type": "ImageScaleBy", "inputs": {"image": ["3", 0], "upscale_method": "lanczos", "scale_by": 2.0}},
        "5": {"class_type": "SeedVR2Preprocess", "inputs": {"resized_images": ["4", 0]}},
        "6": {"class_type": "VAEEncodeTiled", "inputs": {"pixels": ["5", 0], "vae": ["2", 0], "tile_size": 512, "overlap": 128, "temporal_size": 4096, "temporal_overlap": 8}},
        "7": {"class_type": "SeedVR2Conditioning", "inputs": {"model": ["1", 0], "vae_conditioning": ["6", 0]}},
        "8": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "seed": "{{SEED}}", "steps": 1, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple",
                                                   "positive": ["7", 0], "negative": ["7", 1], "latent_image": ["6", 0], "denoise": 1.0}},
        "9": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["8", 0], "vae": ["2", 0], "tile_size": 512, "overlap": 128, "temporal_size": 4096, "temporal_overlap": 8}},
        "10": {"class_type": "SeedVR2PostProcessing", "inputs": {"images": ["9", 0], "original_resized_images": ["4", 0], "color_correction_method": "lab"}},
        "11": {"class_type": "SaveImage", "inputs": {"images": ["10", 0], "filename_prefix": "studio/seedvr2_upscale"}},
    }


def krea_lora_t2i():
    wf = krea_t2i()
    wf["4"]["inputs"]["lora_name"] = "{{LORA}}"
    wf["10"]["inputs"]["filename_prefix"] = "studio/krea2_lora_t2i"
    return wf


def klein4b_lora_t2i():
    s = (WF / "flux2/text_to_image.json").read_text("utf-8")
    wf = json.loads(re.sub(r"\{\{(WIDTH|HEIGHT|SEED)\}\}", "1", s).replace('"{{PROMPT}}"', '"x"'))
    # UNETLoader bleibt Quelle des Modells; LoRA dazwischen schalten
    unet = [k for k, v in wf.items() if v["class_type"] == "UNETLoader"][0]
    users = [k for k, v in wf.items() if any(isinstance(x, list) and x[0] == unet for x in v["inputs"].values())]
    out = s.replace('"filename_prefix": "ref_studio/flux2_t2i"', '"filename_prefix": "studio/flux2_lora_t2i"')
    node = ',\n "300": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["%s", 0], "lora_name": "{{LORA}}", "strength_model": {{STRENGTH}}}}\n}' % unet
    out = out.rstrip()
    out = out[:-1].rstrip() + node
    for u in users:
        if u == "300":
            continue
        out_json = json.loads(re.sub(r"\{\{(WIDTH|HEIGHT|SEED|STRENGTH)\}\}", "1", out).replace('"{{PROMPT}}"', '"x"').replace('"{{LORA}}"', '"x"'))
    # Referenzen des Guiders auf die LoRA umlenken
    out = re.sub(r'("class_type": "CFGGuider",\s*"inputs": \{\s*"model": \[\s*)"%s"' % unet, r'\1"300"', out)
    assert '"300"' in out.split('"CFGGuider"')[1][:200], "CFGGuider nicht umgelenkt"
    return out


def krea_t2i():
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "krea2_turbo_fp8_scaled.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_4b_fp8_scaled.safetensors", "type": "krea2", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
        "4": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": LORA_W, "strength_model": "{{STRENGTH}}"}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": "{{PROMPT}}", "clip": ["2", 0]}},
        "6": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["5", 0]}},
        "7": {"class_type": "EmptySD3LatentImage", "inputs": {"width": "{{WIDTH}}", "height": "{{HEIGHT}}", "batch_size": 1}},
        "8": {"class_type": "KSampler", "inputs": {"model": ["4", 0], "seed": "{{SEED}}", "steps": 10, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple",
                                                   "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0], "denoise": 1.0}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": "studio/krea2_weight_t2i"}},
    }


def krea_identity_slider():
    t = (WF / "krea/krea2_identity_edit_2.json").read_text("utf-8")
    t = t.replace('"filename_prefix": "studio/krea2_identity_edit_2"', '"filename_prefix": "studio/krea2_identity_slider_2"')
    wf = json.loads(re.sub(r"\{\{(WIDTH|HEIGHT|SEED)\}\}", "1", t).replace('"{{PROMPT}}"', '"x"').replace('"{{REF1}}"', '"x"').replace('"{{REF2}}"', '"x"'))
    return t, wf


def h3_sheet():
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_int8_convrot.safetensors", "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "4": {"class_type": "LoadImage", "inputs": {"image": "{{REF1}}"}},
        "5": {"class_type": "MiniMaxH3ReferenceToVideo", "inputs": {"clip": ["2", 0], "vae": ["3", 0], "prompt": "{{PROMPT}}", "width": "{{SHEET_W}}", "height": "{{SHEET_H}}",
                                                                      "length": 5, "ref_image_size": "{{REFSIZE}}", "ref_images.ref_image_0": ["4", 0]}},
        "6": {"class_type": "RandomNoise", "inputs": {"noise_seed": "{{SEED}}"}},
        "7": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "er_sde"}},
        "8": {"class_type": "BasicScheduler", "inputs": {"model": ["1", 0], "scheduler": "beta", "steps": "{{STEPS}}", "denoise": 1.0}},
        "9": {"class_type": "BasicGuider", "inputs": {"model": ["1", 0], "conditioning": ["5", 0]}},
        "10": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["6", 0], "guider": ["9", 0], "sampler": ["7", 0], "sigmas": ["8", 0], "latent_image": ["5", 1]}},
        "11": {"class_type": "VAEDecode", "inputs": {"samples": ["10", 0], "vae": ["3", 0]}},
        "12": {"class_type": "ImageFromBatch", "inputs": {"image": ["11", 0], "batch_index": 0, "length": 1}},
        "13": {"class_type": "SaveImage", "inputs": {"images": ["12", 0], "filename_prefix": "studio/h3_charsheet"}},
    }


def h3_video(n):
    """Ref2Video: n Referenzbilder -> kurzer Clip (Turbo-LoRA, 4 Schritte, ohne Ton) + ein Standbild aus der Mitte als Vorschau."""
    g = {"1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
         "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_int8_convrot.safetensors", "type": "minimax", "device": "default"}},
         "3": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
         "4": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors", "strength_model": 1.0}}}
    node = {"clip": ["2", 0], "vae": ["3", 0], "prompt": "{{PROMPT}}", "width": "{{VID_W}}", "height": "{{VID_H}}", "length": "{{FRAMES}}", "ref_image_size": "match"}
    for i in range(n):
        g[str(20 + i)] = {"class_type": "LoadImage", "inputs": {"image": "{{REF%d}}" % (i + 1)}}
        node[f"ref_images.ref_image_{i}"] = [str(20 + i), 0]
    g["5"] = {"class_type": "MiniMaxH3ReferenceToVideo", "inputs": node}
    g.update({
        "6": {"class_type": "RandomNoise", "inputs": {"noise_seed": "{{SEED}}"}},
        "7": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "er_sde"}},
        "8": {"class_type": "BasicScheduler", "inputs": {"model": ["4", 0], "scheduler": "beta", "steps": 4, "denoise": 1.0}},
        "9": {"class_type": "BasicGuider", "inputs": {"model": ["4", 0], "conditioning": ["5", 0]}},
        "10": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["6", 0], "guider": ["9", 0], "sampler": ["7", 0], "sigmas": ["8", 0], "latent_image": ["5", 1]}},
        "11": {"class_type": "VAEDecode", "inputs": {"samples": ["10", 0], "vae": ["3", 0]}},
        "12": {"class_type": "ImageFromBatch", "inputs": {"image": ["11", 0], "batch_index": 8, "length": 1}},
        "13": {"class_type": "SaveImage", "inputs": {"images": ["12", 0], "filename_prefix": "studio/h3_video_still"}},
        "14": {"class_type": "CreateVideo", "inputs": {"images": ["11", 0], "fps": 24}},
        "15": {"class_type": "SaveVideo", "inputs": {"video": ["14", 0], "filename_prefix": "studio/h3_video", "format": "auto", "codec": "auto"}}})
    return g


def h3_video_hd(n, post=False, audio=False, lite=False):
    """Ref2Video HD (nach dem Civitai-Workflow "MiniMax H3 Ref2VA ... LTX 2.3 Upscaler", LatentHeart): H3 Ref2VA mit Turbo-LoRA
    (ema_ckpt850, 4 Schritte) erzeugt Clip + Ton, danach LTX-2.3-Distilled: latent 2x hochskaliert, 3 Schritte Denoise 0,3, Ton bleibt."""
    g = h3_video(n)
    # Turbo-LoRA v0.1 (Comfy-Org): mit ema_ckpt850 trat in 3 von 4 getesteten Seeds ein gelbes Punktraster auf, mit v0.1 in 0 von 6 (docs/knowledge/modelltests.md)
    g["4"]["inputs"]["lora_name"] = "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"
    g["30"] = {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}}
    g["5"]["inputs"]["audio_vae"] = ["30", 0]
    if audio:  # Audio-Referenz (<Audio 1>), auf Clip-Laenge gekuerzt
        g["32"] = {"class_type": "LoadAudio", "inputs": {"audio": "{{AUDIO}}"}}
        g["33"] = {"class_type": "TrimAudioDuration", "inputs": {"audio": ["32", 0], "start_index": 0.0, "duration": "{{AUDIO_SECS}}"}}
        g["5"]["inputs"]["ref_audios.ref_audio_0"] = ["33", 0]
    g["31"] = {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["10", 0], "vae": ["30", 0]}}
    if lite:  # nur Ref2VA (Turbo, Ton), ohne LTX-Schritt: bis 15 s auf 8 GB
        g["14"]["inputs"]["audio"] = ["31", 0]
        g["13"]["inputs"]["filename_prefix"] = "studio/h3_video_base_still"
        g["15"]["inputs"]["filename_prefix"] = "studio/h3_video_base"
        return g
    for k in ("12", "13", "14", "15"):
        del g[k]
    g.update({
        "40": {"class_type": "UNETLoader", "inputs": {"unet_name": "LTX2.3/ltx-2.3-22b-distilled-1.1_transformer_only_int8_convrot.safetensors", "weight_dtype": "default"}},
        "41": {"class_type": "DualCLIPLoader", "inputs": {"clip_name1": "gemma_3_12B_it_fp8_scaled.safetensors", "clip_name2": "ltx-2.3_text_projection_bf16.safetensors", "type": "ltxv", "device": "default"}},
        "42": {"class_type": "VAELoader", "inputs": {"vae_name": "LTX23_video_vae_bf16.safetensors"}},
        "43": {"class_type": "VAELoader", "inputs": {"vae_name": "LTX23_audio_vae_bf16.safetensors"}},
        "44": {"class_type": "LatentUpscaleModelLoader", "inputs": {"model_name": "ltx-2.3-spatial-upscaler-x2-1.1.safetensors"}},
        "45": {"class_type": "LTXVAudioVAEEncode", "inputs": {"audio": ["31", 0], "audio_vae": ["43", 0]}},
        "46": {"class_type": "SolidMask", "inputs": {"value": 0.0, "width": 512, "height": 512}},
        "47": {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["45", 0], "mask": ["46", 0]}},
        "48": {"class_type": "VAEEncode", "inputs": {"pixels": ["11", 0], "vae": ["42", 0]}},
        "49": {"class_type": "LTXVLatentUpsampler", "inputs": {"samples": ["48", 0], "upscale_model": ["44", 0], "vae": ["42", 0]}},
        "50": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["41", 0], "text": "8K Ultra high quality video. {{PROMPT}}"}},
        "51": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["50", 0]}},
        "52": {"class_type": "LTXVConditioning", "inputs": {"positive": ["50", 0], "negative": ["51", 0], "frame_rate": 24.0}},
        "53": {"class_type": "ImageFromBatch", "inputs": {"image": ["11", 0], "batch_index": 0, "length": 1}},
        "54": {"class_type": "LTXVAddGuide", "inputs": {"positive": ["52", 0], "negative": ["52", 1], "vae": ["42", 0], "latent": ["49", 0], "image": ["53", 0], "frame_idx": 0, "strength": 0.8}},
        "55": {"class_type": "LTXVConcatAVLatent", "inputs": {"video_latent": ["54", 2], "audio_latent": ["47", 0]}},
        "56": {"class_type": "CFGGuider", "inputs": {"model": ["40", 0], "positive": ["54", 0], "negative": ["54", 1], "cfg": 1.0}},
        "57": {"class_type": "BasicScheduler", "inputs": {"model": ["40", 0], "scheduler": "beta", "steps": 3, "denoise": 0.3}},
        "58": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "59": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["6", 0], "guider": ["56", 0], "sampler": ["58", 0], "sigmas": ["57", 0], "latent_image": ["55", 0]}},
        "60": {"class_type": "LTXVSeparateAVLatent", "inputs": {"av_latent": ["59", 0]}},
        "61": {"class_type": "LTXVCropGuides", "inputs": {"positive": ["54", 0], "negative": ["54", 1], "latent": ["60", 0]}},
        "62": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["61", 2], "vae": ["42", 0], "tile_size": 512, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}},
        "63": {"class_type": "ImageFromBatch", "inputs": {"image": ["62", 0], "batch_index": 8, "length": 1}},
        "13": {"class_type": "SaveImage", "inputs": {"images": ["63", 0], "filename_prefix": "studio/h3_video_hd_still"}},
        "64": {"class_type": "CreateVideo", "inputs": {"images": ["62", 0], "fps": 24, "audio": ["31", 0]}},
        "15": {"class_type": "SaveVideo", "inputs": {"video": ["64", 0], "filename_prefix": "studio/h3_video_hd", "format": "auto", "codec": "auto"}}})
    if post:  # RIFE x2 (24 -> 48 Bilder/s) und NVIDIA RTX VSR x2, Ton bleibt
        g["70"] = {"class_type": "RIFE VFI", "inputs": {"ckpt_name": "rife49.pth", "frames": ["62", 0], "clear_cache_after_n_frames": 10, "multiplier": 2, "fast_mode": True,
                                                         "ensemble": True, "scale_factor": 1.0, "dtype": "bfloat16", "torch_compile": False, "batch_size": 1}}
        g["71"] = {"class_type": "RTXVideoSuperResolution", "inputs": {"images": ["70", 0], "resize_type": "scale by multiplier", "resize_type.scale": 2.0, "quality": "ULTRA",
                                                                        "strength": 1.0, "image_encoding": "8-bit RGB"}}
        g["64"]["inputs"].update(images=["71", 0], fps=48)
        g["15"]["inputs"]["filename_prefix"] = "studio/h3_video_full"
        g["13"]["inputs"]["filename_prefix"] = "studio/h3_video_full_still"
    return g


STYLE_LORA = "h3_style_transfer_DS_step1080.safetensors"
STYLE_PREFIX = "Styl3_transf3r, Use <Picture 1> as the exact style reference. "


def h3_style_video():
    """Stil-Clip: ein Stilbild (<Picture 1>) + Inhalts-Prompt -> Clip im Stil des Bildes (H3 Ref2VA, Style-Transfer-LoRA 1,0 hinter der Turbo-LoRA v0.1,
    8 Schritte, er_sde/beta; getestete Variante "S_b" aus scripts/h3_style_test.py). Der Trigger der LoRA steht fest im Prompt, PROMPT enthaelt nur
    Stil-Stichworte und die Inhaltsbeschreibung."""
    g = h3_video_hd(1, audio=False, lite=True)
    g["5"]["inputs"]["prompt"] = STYLE_PREFIX + "{{PROMPT}}"
    g["41"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["4", 0], "lora_name": STYLE_LORA, "strength_model": 1.0}}
    g["8"]["inputs"].update(steps=8, model=["41", 0])
    g["9"]["inputs"]["model"] = ["41", 0]
    g["13"]["inputs"]["filename_prefix"] = "studio/h3_style_still"
    g["15"]["inputs"]["filename_prefix"] = "studio/h3_style"
    return g


def video_post():
    """Nachbearbeitung eines fertigen Clips: RIFE x2 (48 Bilder/s) und NVIDIA RTX VSR x2, Ton bleibt. Eigener Auftrag, damit beim Hochskalieren keine
    Modelle im RAM liegen (als Teil des Erzeug-Workflows reichte der Arbeitsspeicher bei vielen Referenzen nicht)."""
    return {
        "1": {"class_type": "LoadVideo", "inputs": {"file": "{{VIDEO}}"}},
        "2": {"class_type": "GetVideoComponents", "inputs": {"video": ["1", 0]}},
        "3": {"class_type": "RIFE VFI", "inputs": {"ckpt_name": "rife49.pth", "frames": ["2", 0], "clear_cache_after_n_frames": 10, "multiplier": 2, "fast_mode": True,
                                                    "ensemble": True, "scale_factor": 1.0, "dtype": "bfloat16", "torch_compile": False, "batch_size": 1}},
        "4": {"class_type": "RTXVideoSuperResolution", "inputs": {"images": ["3", 0], "resize_type": "scale by multiplier", "resize_type.scale": 2.0, "quality": "ULTRA",
                                                                    "strength": 1.0, "image_encoding": "8-bit RGB"}},
        "5": {"class_type": "ImageFromBatch", "inputs": {"image": ["4", 0], "batch_index": 8, "length": 1}},
        "6": {"class_type": "SaveImage", "inputs": {"images": ["5", 0], "filename_prefix": "studio/video_post_still"}},
        "7": {"class_type": "CreateVideo", "inputs": {"images": ["4", 0], "fps": 48, "audio": ["2", 1]}},
        "8": {"class_type": "SaveVideo", "inputs": {"video": ["7", 0], "filename_prefix": "studio/video_post", "format": "auto", "codec": "auto"}},
    }


def krea_youth_photo():
    """Kinder-/Jugend-Modus, Foto-Stil: Krea 2 Turbo ohne jede LoRA, keine Variablen ausser Prompt/Seed/Groesse."""
    import copy
    wf = copy.deepcopy(krea_lora_t2i())
    node = wf.pop("4")
    for n in wf.values():
        if n["inputs"].get("model") == ["4", 0]:
            n["inputs"]["model"] = list(node["inputs"]["model"])
    wf["10"]["inputs"]["filename_prefix"] = "studio/krea2_youth_photo_t2i"
    return wf


def main():
    dump("krea/krea2_youth_photo_t2i.json", krea_youth_photo())
    for k in range(2, 6):
        dump(f"h3/h3_ref2video_{k}.json", h3_video(k))
    for k in range(1, H3_MAX_REFS + 1):
        dump(f"h3/h3_ref2video_base_a_{k}.json", h3_video_hd(k, audio=True, lite=True))
        if k <= 5 and k >= 2:
            dump(f"h3/h3_ref2video_hd_{k}.json", h3_video_hd(k))
            dump(f"h3/h3_ref2video_full_{k}.json", h3_video_hd(k, post=True))
        dump(f"h3/h3_ref2video_hd_a_{k}.json", h3_video_hd(k, audio=True))
        dump(f"h3/h3_ref2video_full_a_{k}.json", h3_video_hd(k, post=True, audio=True))
    dump("h3/video_post_1.json", video_post())
    dump("h3/h3_style_transfer_1.json", h3_style_video())
    dump("h3/h3_charsheet_1.json", h3_sheet())
    dump("seedvr2/seedvr2_upscale_1.json", seedvr2())
    dump("krea/krea2_lora_t2i.json", krea_lora_t2i())
    (WF / "flux2/lora_t2i.json").write_text(klein4b_lora_t2i(), "utf-8")
    dump("h3/h3_charsheet_closeups_2.json", h3_closeups())
    dump("qwen/qwen21_edit_lora_1.json", qwen21_edit(1))
    dump("qwen/qwen21_edit_lora_2.json", qwen21_edit(2))
    (WF / "flux2/9b_lora_t2i.json").write_text(klein9b_lora_t2i(), "utf-8")
    dump("qwen/qwen21_person_swap_2.json", qwen21())
    dump("krea/krea2_weight_t2i.json", krea_t2i())
    # Identity-Edit + Gewichts-Slider: zweite LoRA hinter der Identity-LoRA
    t = (WF / "krea/krea2_identity_edit_2.json").read_text("utf-8")
    t = t.replace('"filename_prefix": "studio/krea2_identity_edit_2"', '"filename_prefix": "studio/krea2_identity_slider_2"')
    node = ',\n "18": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["4", 0], "lora_name": "%s", "strength_model": {{STRENGTH}}}}\n}' % LORA_W
    t = t.rstrip()
    assert t.endswith("}")
    t = t[:-1].rstrip() + node
    t = t.replace('"model": [\n   "4",\n   0\n  ],\n   "source_latent"', '"model": [\n   "18",\n   0\n  ],\n   "source_latent"')
    if '"18",' not in t:  # Format des Quellworkflows nicht wie erwartet
        t = re.sub(r'("class_type": "Krea2EditModelPatch",\s*"inputs": \{\s*"model": \[\s*)"4"', r'\1"18"', t)
    assert '"18"' in t
    (WF / "krea/krea2_identity_slider_2.json").write_text(t, "utf-8")
    # Klein 9B Stil-LoRA: multiref.1 mit PULPKHOR statt RealSkin/HighDetail
    base = (WF / "flux2/9b_multiref_1.json")
    s = base.read_text("utf-8")
    s = s.replace("CIV_RealSkin__RealSkin.safetensors", "PULPKHOR.safetensors").replace('"strength_model": 0.7', '"strength_model": {{STRENGTH}}', 1)
    s = s.replace('"strength_model": 0.7', '"strength_model": 0.0').replace("studio/", "studio/")
    (WF / "flux2/9b_style_pulpkhor_1.json").write_text(s, "utf-8")
    m = json.loads((WF / "manifest.json").read_text("utf-8"))
    ids = {w["id"]: w for w in m["workflows"]}

    def add(after, entry):
        if entry["id"] in ids:
            return
        i = [k for k, x in enumerate(m["workflows"]) if x["id"] == after][0]
        m["workflows"].insert(i + 1, entry)
        ids[entry["id"]] = entry
    common = dict(version="1.0.0", mode="generate", experimental=True, tested=False, outputs=["images"], min_vram_gb=8,
                  errors="ComfyError mit Klartext; ungueltige Eingaben werden vor dem Senden abgelehnt")
    add("h3image.charswap.2", {**common, "id": "qwen21.person_swap.2", "engine": "qwen21", "file": "qwen/qwen21_person_swap_2.json",
        "description": "Qwen Image 2.1 Person-Swap (BFS-Body-LoRA, nachgebaut aus dem AusBoss-Workflow): Bild 1 = Szene, Bild 2 = Charakter von Kopf bis Knie; Prompt im Wortlaut des LoRA-Autors (<image1>, <image2>). Experimentell.",
        "refs": {"min": 2, "max": 2}, "size_from": "reference1", "vars": ["SCENE_MP"], "defaults": {"SCENE_MP": 2.0}, "ref_label": "<image{n}>",
        "models": ["qwen_image_2.1_int8_convrot.safetensors", "qwen3vl_8b_int8_convrot.safetensors", "qwen_image_2.1_vae_bf16.safetensors", "bfs_body_swap_v1.0_qwen_2.1.safetensors"],
        "nodes": ["UNETLoader", "CLIPLoader", "VAELoader", "LoraLoaderModelOnly", "QwenImage21Cache", "LoadImage", "ImageScaleToTotalPixels", "TextEncodeQwenImage21", "KSampler", "VAEDecode", "SplitImageWithAlpha", "SaveImage"],
        "inputs": ["PROMPT", "SEED", "REF1", "REF2", "SCENE_MP"], "license_note": "Qwen Research License (nicht kommerziell); nur Bilder von Personen mit Zustimmung"})
    add("qwen21.person_swap.2", {**common, "id": "krea2.weight_slider.0", "engine": "krea2", "file": "krea/krea2_weight_t2i.json",
        "description": "Krea 2 Turbo Text-zu-Bild mit Gewichts-Slider-LoRA (Krea2Weight_v3, Wert STRENGTH von etwa -7 bis 7, negativ = schlank, positiv = kraeftiger). Experimentell.",
        "refs": {"min": 0, "max": 0}, "size_from": "format", "vars": ["STRENGTH"], "defaults": {"STRENGTH": 0.0}, "force_quality": "hd", "ref_label": "image {n}",
        "models": ["krea2_turbo_fp8_scaled.safetensors", "qwen3vl_4b_fp8_scaled.safetensors", "qwen_image_vae.safetensors", LORA_W],
        "nodes": ["UNETLoader", "CLIPLoader", "VAELoader", "LoraLoaderModelOnly", "CLIPTextEncode", "ConditioningZeroOut", "EmptySD3LatentImage", "KSampler", "VAEDecode", "SaveImage"],
        "inputs": ["PROMPT", "SEED", "WIDTH", "HEIGHT", "STRENGTH"], "license_note": "Krea-2-Lizenz pruefen"})
    ie = json.loads(json.dumps(ids["krea2.identity_edit.2"]))
    ie.update(id="krea2.identity_slider.2", file="krea/krea2_identity_slider_2.json", vars=["STRENGTH"], defaults={"STRENGTH": 0.0}, tested=False,
              description="Krea 2 Identity Edit mit zusaetzlichem Gewichts-Slider (Krea2Weight_v3, STRENGTH): Bild 1 = Szene, Bild 2 = Person. Experimentell.")
    ie["models"] = ie["models"] + [LORA_W]
    ie["inputs"] = ie["inputs"] + ["STRENGTH"]
    add("krea2.weight_slider.0", ie)
    st = json.loads(json.dumps(ids["flux2_9b.multiref.1"]))
    st.update(id="flux2_9b.style_pulpkhor.1", file="flux2/9b_style_pulpkhor_1.json", vars=["STRENGTH"], defaults={"STRENGTH": 1.0}, tested=False, experimental=True,
              description="Klein 9B Edit mit Stil-LoRA PULPKHOR (Retro-Comic, civitai 2413450), STRENGTH = LoRA-Staerke. Prompt-Vorschlag des Autors: 'Turn this image into PULPKHOR style. vintage comic illustration. Keep composition. distressed paper textures, scratches, and faint halftone printing dots.' Experimentell.")
    st["models"] = [x for x in st["models"] if not x.startswith("CIV_")] + ["PULPKHOR.safetensors"]
    st["inputs"] = st["inputs"] + ["STRENGTH"]
    add("krea2.identity_slider.2", st)
    add("flux2_9b.style_pulpkhor.1", {**common, "id": "h3.charsheet.1", "engine": "h3image", "file": "h3/h3_charsheet_1.json",
        "description": "MiniMax H3 Charakterbogen aus einem Foto (Ref2VA, nachgebaut aus dem AusBoss-Workflow 'Character Sheet'): vier Ansichten (vorn, Dreiviertel, Seite, hinten) in einem Bild 3072x1536, Fast = 10 Schritte. Prompt im H3-Format (<Picture 1>, <Subject 1>). Experimentell, auf 8 GB ungetestet.",
        "refs": {"min": 1, "max": 1}, "size_from": "reference1", "vars": ["SHEET_W", "SHEET_H", "STEPS", "REFSIZE"],
        "defaults": {"SHEET_W": 3072, "SHEET_H": 1536, "STEPS": 10, "REFSIZE": "max"}, "ref_label": "<Picture {n}>",
        "models": ["minimax_h3_ref2va_pruned_int8_convrot.safetensors", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors", "minimax_h3_video_vae_fp16.safetensors"],
        "nodes": ["UNETLoader", "CLIPLoader", "VAELoader", "LoadImage", "MiniMaxH3ReferenceToVideo", "RandomNoise", "KSamplerSelect", "BasicScheduler", "BasicGuider", "SamplerCustomAdvanced", "VAEDecode", "ImageFromBatch", "SaveImage"],
        "inputs": ["PROMPT", "SEED", "REF1", "SHEET_W", "SHEET_H", "STEPS", "REFSIZE"], "min_vram_gb": 16, "license_note": "MiniMax H3 Community License"})
    prev = "h3.charsheet_closeups.2"
    for k in range(2, 6):
        v = json.loads(json.dumps(ids["h3.charsheet.1"]))
        v.update(id=f"h3.ref2video.{k}", file=f"h3/h3_ref2video_{k}.json", refs={"min": k, "max": k}, size_from="workflow", outputs=["images", "video"],
                 vars=["VID_W", "VID_H", "FRAMES"], defaults={"VID_W": 640, "VID_H": 352, "FRAMES": 22},
                 description=f"MiniMax H3 Ref2Video: kurzer Clip (ohne Ton) aus {k} Referenzbildern (Foto, Charakterbogen, Close-ups ...), Turbo-LoRA, 4 Schritte; Laenge FRAMES = 17*k+5 Bilder (24 je Sekunde). Dazu ein Standbild als Vorschau. Prompt im H3-Format (<Picture n>). Experimentell; getestet mit 5 Referenzen auf 8 GB (640x352: 70 s, 1152x640: 150 s).",
                 models=["minimax_h3_ref2va_pruned_int8_convrot.safetensors", "qwen3vl_32b_minimax_h3_int8_convrot.safetensors", "minimax_h3_video_vae_fp16.safetensors",
                         "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors"],
                 nodes=["UNETLoader", "CLIPLoader", "VAELoader", "LoraLoaderModelOnly", "LoadImage", "MiniMaxH3ReferenceToVideo", "RandomNoise", "KSamplerSelect", "BasicScheduler",
                        "BasicGuider", "SamplerCustomAdvanced", "VAEDecode", "ImageFromBatch", "SaveImage", "CreateVideo", "SaveVideo"],
                 inputs=["PROMPT", "SEED"] + [f"REF{i}" for i in range(1, k + 1)] + ["VID_W", "VID_H", "FRAMES"], min_vram_gb=8)
        add(prev, v)
        prev = v["id"]
    q = json.loads(json.dumps(ids["qwen21.person_swap.2"]))
    for n, (rid, desc) in {1: ("qwen21.edit_lora.1", "Qwen Image 2.1 Edit mit frei waehlbarer LoRA (LORA, STRENGTH; 0 = ohne), 1 Referenz, Ausgabe in der Groesse der Szene (SCENE_MP)."),
                           2: ("qwen21.edit_lora.2", "Qwen Image 2.1 Edit mit frei waehlbarer LoRA (LORA, STRENGTH; 0 = ohne), 2 Referenzen (Bild 1 = Szene/Person, Bild 2 = Outfit oder Charakter).")}.items():
        e = json.loads(json.dumps(q))
        e.update(id=rid, file=f"qwen/qwen21_edit_lora_{n}.json", description=desc + " Experimentell.", refs={"min": n, "max": n},
                 vars=["LORA", "STRENGTH", "SCENE_MP"], defaults={"LORA": "qwen-image-2.1-consistency.safetensors", "STRENGTH": 1.0, "SCENE_MP": 1.0})
        e["models"] = [x for x in e["models"] if not x.startswith("bfs_")]
        e["inputs"] = ["PROMPT", "SEED", "REF1"] + (["REF2"] if n == 2 else []) + ["LORA", "STRENGTH", "SCENE_MP"]
        if n == 1:
            e["nodes"] = [x for x in e["nodes"]]
        add("qwen21.person_swap.2" if n == 1 else "qwen21.edit_lora.1", e)
    su = json.loads(json.dumps(ids["h3.charsheet.1"]))
    su.update(id="seedvr2.upscale.1", engine="seedvr2", file="seedvr2/seedvr2_upscale_1.json", refs={"min": 1, "max": 1}, vars=[], defaults={}, size_from="reference1",
              description="SeedVR2 3B (int8) Upscale 2x mit Farbangleichung (lab), 1 Schritt, getiltes Kodieren/Dekodieren; nachgebaut aus dem AusBoss-Workflow. Experimentell.",
              models=["seedvr2_3b_int8_convrot.safetensors", "seedvr2_ema_vae_fp16.safetensors"],
              nodes=["UNETLoader", "VAELoader", "LoadImage", "ImageScaleBy", "SeedVR2Preprocess", "VAEEncodeTiled", "SeedVR2Conditioning", "KSampler", "VAEDecodeTiled", "SeedVR2PostProcessing", "SaveImage"],
              inputs=["SEED", "REF1"], ref_label="image {n}", min_vram_gb=8, license_note="SeedVR2-Lizenz pruefen")
    su.pop("faces_same_person", None)  # Kopie vom Charakterbogen: Hochskalieren zeigt keine Ansichten derselben Person
    add("h3.charsheet_closeups.2", su)
    cu = json.loads(json.dumps(ids["h3.charsheet.1"]))
    cu.update(id="h3.charsheet_closeups.2", file="h3/h3_charsheet_closeups_2.json", refs={"min": 2, "max": 2},
              description="H3 Close-ups (vorn, Dreiviertel, Profil, hinten) in einer Reihe 3072x768 zum Charakterbogen: Bild 1 = Foto, Bild 2 = fertiger Bogen. Nachgebaut aus dem AusBoss-Workflow. Experimentell.",
              defaults={"SHEET_W": 3072, "SHEET_H": 768, "STEPS": 10, "REFSIZE": "max"}, inputs=["PROMPT", "SEED", "REF1", "REF2", "SHEET_W", "SHEET_H", "STEPS", "REFSIZE"])
    add("h3.charsheet.1", cu)
    kl = json.loads(json.dumps(ids["flux2_9b.text_to_image"]))
    kl.update(id="flux2_9b.lora_t2i.0", file="flux2/9b_lora_t2i.json", vars=["LORA", "STRENGTH"], defaults={"LORA": "PULPKHOR.safetensors", "STRENGTH": 1.0}, experimental=True, tested=False,
              description="Klein 9B Text-zu-Bild mit frei waehlbarer Stil-LoRA (LORA, STRENGTH), z. B. Sprite-Sheets (gmsspritesheet). Experimentell.")
    kl["models"] = [x for x in kl["models"] if not x.startswith("CIV_")]
    kl["inputs"] = ["PROMPT", "SEED", "WIDTH", "HEIGHT", "LORA", "STRENGTH"]
    add("flux2_9b.style_pulpkhor.1", kl)
    k4 = json.loads(json.dumps(ids["flux2.text_to_image"]))
    k4.update(id="flux2.lora_t2i.0", file="flux2/lora_t2i.json", vars=["LORA", "STRENGTH"], defaults={"LORA": "limbicnation_pixel_art_klein4b.safetensors", "STRENGTH": 1.0},
              experimental=True, tested=False, inputs=["PROMPT", "SEED", "WIDTH", "HEIGHT", "LORA", "STRENGTH"],
              description="Klein 4B Text-zu-Bild mit frei waehlbarer LoRA (LORA, STRENGTH), z. B. Pixel-Art-Sprites (Limbicnation). Experimentell.")
    k4["nodes"] = sorted(set(k4["nodes"]) | {"LoraLoaderModelOnly"})
    add("flux2_9b.lora_t2i.0", k4)
    kr = json.loads(json.dumps(ids["krea2.weight_slider.0"]))
    kr.update(id="krea2.lora_t2i.0", file="krea/krea2_lora_t2i.json", vars=["LORA", "STRENGTH"], defaults={"LORA": "krea2_style_airy_anime_watercolor.safetensors", "STRENGTH": 1.0},
              inputs=["PROMPT", "SEED", "WIDTH", "HEIGHT", "LORA", "STRENGTH"], tested=False,
              description="Krea 2 Turbo Text-zu-Bild mit frei waehlbarer Stil-LoRA (LORA, STRENGTH), z. B. fal Krea-2-Style-LoRAs; Trigger am Ende des Prompts. Experimentell.")
    kr["models"] = [x for x in kr["models"] if x != LORA_W]
    add("krea2.weight_slider.0", kr)
    (WF / "manifest.json").write_text(json.dumps(m, indent=1, ensure_ascii=False), "utf-8")
    print("ok")


if __name__ == "__main__":
    main()
