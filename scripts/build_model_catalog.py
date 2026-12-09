"""Erzeugt workflows/models_catalog.json: Quellen, Groessen und SHA-256 der Modelldateien aus den Workflows.

Groessen und Pruefsummen werden bei HuggingFace abgefragt (Dateiliste per API); GitHub-Dateien tragen die bekannte Pruefsumme.
Civitai-Dateien sind nur als "manuell" gefuehrt (Anmeldung im Browser noetig). Aufruf: python scripts/build_model_catalog.py
"""
import json
import urllib.request
from pathlib import Path

WF = Path(__file__).resolve().parents[1] / "workflows"
HF = "https://huggingface.co/"


def hf(repo, path, folder, license_, note=""):
    return {"kind": "hf", "repo": repo, "path": path, "folder": folder, "license": license_, "note": note}


# Datei -> Quelle. folder = Unterordner in ComfyUI/models/
SOURCES = {
    "flux-2-klein-4b-fp8.safetensors": hf("black-forest-labs/FLUX.2-klein-4b-fp8", "flux-2-klein-4b-fp8.safetensors", "diffusion_models", "Apache-2.0"),
    "flux2-vae.safetensors": hf("Comfy-Org/flux2-dev", "split_files/vae/flux2-vae.safetensors", "vae", "FLUX.2 [dev] Non-Commercial (VAE)"),
    "qwen_3_4b.safetensors": hf("Comfy-Org/flux2-klein-4b", "split_files/text_encoders/qwen_3_4b.safetensors", "text_encoders", "Apache-2.0 (Qwen3)"),
    "qwen_3_8b_fp8mixed.safetensors": hf("Comfy-Org/flux2-klein-9b", "split_files/text_encoders/qwen_3_8b_fp8mixed.safetensors", "text_encoders", "Apache-2.0 (Qwen3)"),
    "flux-2-klein-9b-Q8_0.gguf": hf("unsloth/FLUX.2-klein-9B-GGUF", "flux-2-klein-9b-Q8_0.gguf", "unet", "FLUX Non-Commercial License (nur privat)"),
    "qwen-image-edit-2511-Q5_K_M.gguf": hf("unsloth/Qwen-Image-Edit-2511-GGUF", "qwen-image-edit-2511-Q5_K_M.gguf", "diffusion_models", "Apache-2.0",
                                           "Die getestete Datei (15,03 GB) stammt aus einer anderen Quelle als dieser Katalogeintrag (15,40 GB); gleiche Quantisierung, Ergebnisse koennen leicht abweichen."),
    "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors": hf("lightx2v/Qwen-Image-Edit-2511-Lightning", "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors", "loras", "Apache-2.0"),
    "qwen-image-edit-2511-multiple-angles-lora.safetensors": hf("fal/Qwen-Image-Edit-2511-Multiple-Angles-LoRA", "qwen-image-edit-2511-multiple-angles-lora.safetensors", "loras", "Apache-2.0"),
    "qwen_2.5_vl_7b_fp8_scaled.safetensors": hf("Comfy-Org/Qwen-Image_ComfyUI", "split_files/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors", "text_encoders", "Apache-2.0 (Qwen2.5-VL)"),
    "qwen_image_vae.safetensors": hf("Comfy-Org/Qwen-Image_ComfyUI", "split_files/vae/qwen_image_vae.safetensors", "vae", "Apache-2.0"),
    "sam3.1_multiplex_fp16.safetensors": hf("Comfy-Org/sam3.1", "checkpoints/sam3.1_multiplex_fp16.safetensors", "checkpoints", "SAM-Lizenz von Meta (siehe Modellkarte)"),
    "minimax_h3_image_pruned_int8_convrot.safetensors": hf("Comfy-Org/MiniMax-H3-Image", "diffusion_models/minimax_h3_image_pruned_int8_convrot.safetensors", "diffusion_models", "MiniMax H3 Community License (Nutzungsbedingungen pruefen)"),
    "minimax_h3_image_vae_fp16.safetensors": hf("Comfy-Org/MiniMax-H3-Image", "vae/minimax_h3_image_vae_fp16.safetensors", "vae", "MiniMax H3 Community License"),
    "qwen3vl_32b_minimax_h3_int8_convrot.safetensors": hf("Comfy-Org/MiniMax-H3", "text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors", "text_encoders", "MiniMax H3 Community License"),
    "h3_image_character_swap_v1.safetensors": hf("akatz-ai/MiniMax-H3-Image-Character-Swap-LoRA", "h3_image_character_swap_v1.safetensors", "loras",
                                                 "MiniMax-H3-Image Community License (Nutzungsbedingungen pruefen)"),
    "krea2/krea2_identity_edit_v2.safetensors": hf("conradlocke/krea2-identity-edit", "krea2_identity_edit_v2.safetensors", "loras", "Krea-2-Identity-Edit-Lizenz (LICENSE_V2 im Repo pruefen)"),
    "krea2_turbo_fp8_scaled.safetensors": {"kind": "manual", "folder": "diffusion_models", "license": "Krea-2-Lizenz pruefen", "note": "Krea 2 Turbo (fp8 scaled): liegt in der bestehenden ComfyUI-Installation, Quelle nicht im Katalog."},
    "qwen3vl_4b_fp8_scaled.safetensors": {"kind": "manual", "folder": "text_encoders", "license": "Apache-2.0 (Qwen3-VL)", "note": "Qwen3-VL-4B-Encoder fuer Krea 2: liegt in der bestehenden ComfyUI-Installation, Quelle nicht im Katalog."},
    "minimax_h3_image_pruned_w4a8.safetensors": hf("Comfy-Org/MiniMax-H3-Image", "diffusion_models/minimax_h3_image_pruned_w4a8.safetensors", "diffusion_models", "MiniMax H3 Community License"),
    "minimax_h3_pdmd_2nfe_comfyui.safetensors": hf("akhaliq/p-h3-image-pdmd-2step", "minimax_h3_pdmd_2nfe_comfyui.safetensors", "loras", "laut Modellseite pruefen (Fast-LoRA fuer H3 Image)"),
    "qwen_image_2.1_int8_convrot.safetensors": hf("Comfy-Org/Qwen-Image-2.1", "diffusion_models/qwen_image_2.1_int8_convrot.safetensors", "diffusion_models", "Qwen Research License (nicht kommerziell)"),
    "qwen3vl_8b_int8_convrot.safetensors": hf("Comfy-Org/Qwen-Image-2.1", "text_encoders/qwen3vl_8b_int8_convrot.safetensors", "text_encoders", "Qwen Research License"),
    "qwen_image_2.1_vae_bf16.safetensors": hf("Comfy-Org/Qwen-Image-2.1", "vae/qwen_image_2.1_vae_bf16.safetensors", "vae", "Qwen Research License"),
    "bfs_body_swap_v1.0_qwen_2.1.safetensors": hf("Alissonerdx/BFS-Best-Face-Swap", "bfs_body_swap_v1.0_qwen_2.1.safetensors", "loras", "MIT (BFS), nur mit Zustimmung der abgebildeten Personen"),
    "krea2_style_airy_anime_watercolor.safetensors": {"kind": "manual", "folder": "loras", "license": "fal Krea-2-Style-LoRA, Lizenz pruefen", "note": "Aquarell-Anime-Stil (Illustration), fest im Kinder-/Jugend-Workflow krea2.youth_t2i.0."},
    "Krea2Weight_v3.safetensors": {"kind": "manual", "folder": "loras", "license": "laut Civitai-Seite des Autors", "note": "Gewichts-Slider fuer Krea 2 (civitai 2513759, Version Krea2): Download nur im angemeldeten Browser."},
    "PULPKHOR.safetensors": {"kind": "manual", "folder": "loras", "license": "laut Civitai-Seite des Autors", "note": "Stil-LoRA Retro-Comic fuer Klein 9B (civitai 2413450): Download nur im angemeldeten Browser."},
    "minimax_h3_ref2va_pruned_int8_convrot.safetensors": hf("Comfy-Org/MiniMax-H3", "diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors", "diffusion_models", "MiniMax H3 Community License"),
    "minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors": hf("Comfy-Org/MiniMax-H3", "loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors", "loras", "MiniMax H3 Community License (pruefen)"),
    "h3_style_transfer_DS_step1080.safetensors": hf("Ashmotv/H3-Style-Transfer-LoRA", "Style_transfer_DS_step1080.safetensors", "loras", "MiniMax H3 Community License (Karte des Autors pruefen)",
                                                   "Style-Transfer-LoRA (Ashmotv), im Studio-ComfyUI unter dem Namen h3_style_transfer_DS_step1080.safetensors; Download ohne Anmeldung."),
    "minimax_h3_video_vae_fp16.safetensors": hf("Comfy-Org/MiniMax-H3", "vae/minimax_h3_video_vae_fp16.safetensors", "vae", "MiniMax H3 Community License"),
    "minimax_h3/minimax_h3_turbo_4step_ema_ckpt850_pruned_comfyui.safetensors": hf("drbaph/MiniMax-H3-Turbo-Lora-ComfyUI", "minimax_h3_turbo_4step_ema_ckpt850_pruned_comfyui.safetensors", "loras", "MiniMax H3 Community License (pruefen); Datei im Studio-ComfyUI unter loras/minimax_h3/"),
    "minimax_h3_audio_vae_fp32.safetensors": hf("Comfy-Org/MiniMax-H3", "vae/minimax_h3_audio_vae_fp32.safetensors", "vae", "MiniMax H3 Community License"),
    "LTX2.3/ltx-2.3-22b-distilled-1.1_transformer_only_int8_convrot.safetensors": hf("Kijai/LTX2.3_comfy", "diffusion_models/ltx-2.3-22b-distilled-1.1_transformer_only_int8_convrot.safetensors", "diffusion_models", "LTX-2.3-Lizenz (Modellkarte pruefen)"),
    "gemma_3_12B_it_fp8_scaled.safetensors": hf("Comfy-Org/ltx-2", "split_files/text_encoders/gemma_3_12B_it_fp8_scaled.safetensors", "text_encoders", "Gemma-Nutzungsbedingungen (Google)"),
    "ltx-2.3_text_projection_bf16.safetensors": hf("Kijai/LTX2.3_comfy", "text_encoders/ltx-2.3_text_projection_bf16.safetensors", "text_encoders", "LTX-2.3-Lizenz (Modellkarte pruefen)"),
    "LTX23_video_vae_bf16.safetensors": hf("Kijai/LTX2.3_comfy", "vae/LTX23_video_vae_bf16.safetensors", "vae", "LTX-2.3-Lizenz (Modellkarte pruefen)"),
    "LTX23_audio_vae_bf16.safetensors": hf("Kijai/LTX2.3_comfy", "vae/LTX23_audio_vae_bf16.safetensors", "vae", "LTX-2.3-Lizenz (Modellkarte pruefen)"),
    "ltx-2.3-spatial-upscaler-x2-1.1.safetensors": hf("Lightricks/LTX-2.3", "ltx-2.3-spatial-upscaler-x2-1.1.safetensors", "latent_upscale_models", "LTX-2.3-Lizenz (Modellkarte pruefen)"),
    "rife49.pth": {"kind": "manual", "folder": "(Custom Node) comfyui-frame-interpolation/ckpts/rife", "license": "MIT (RIFE / Frame-Interpolation-Node)", "note": "RIFE 4.9: liegt im Ordner ckpts/rife des Custom Nodes comfyui-frame-interpolation (aus der bestehenden Installation kopiert, sonst laedt der Node ihn selbst)."},
    "qwen-image-2.1-consistency.safetensors": {"kind": "manual", "folder": "loras", "license": "laut Civitai-Seite des Autors", "note": "Qwen Image 2.1 Consistency LoRA (civitai 2969143): Download nur im angemeldeten Browser."},
    "qwen-image-2.1-outfit-swap.safetensors": {"kind": "manual", "folder": "loras", "license": "laut Civitai-Seite des Autors", "note": "Qwen Image 2.1 Outfit Swap Consistency LoRA (civitai 2983159): Download nur im angemeldeten Browser."},
    "gmsspritesheet1.safetensors": hf("Mystic07/flux-lora-spritesheet", "gmsspritesheet1.safetensors", "loras", "FLUX.1-dev Non-Commercial (laut Modellkarte); Trigger gmsspritesheet"),
    "refcontrol_klein9b_pose_v2.safetensors": hf("thedeoxen/refcontrol-FLUX.2-klein-9B-reference-pose-lora", "refcontrol_v2_poses.safetensors", "loras",
                                                  "Apache-2.0 (LoRA, laut Modellkarte); Basis Klein 9B nur privat/nicht kommerziell"),
    "flux-2-klein-base-9b-Q8_0.gguf": hf("unsloth/FLUX.2-klein-base-9B-GGUF", "flux-2-klein-base-9b-Q8_0.gguf", "unet", "FLUX Non-Commercial License (nur privat)",
                                         "Klein-BASE 9B (nicht distilled), Basis der Pose-LoRA; ca. 28 Schritte, CFG 4."),
    "yolox_l.torchscript.pt": hf("hr16/yolox-onnx", "yolox_l.torchscript.pt", "(Custom Node) comfyui_controlnet_aux/ckpts/hr16/yolox-onnx", "Apache-2.0 (YOLOX; DWPose)",
                                 "Personen-Erkennung fuer DWPose (Custom Node comfyui_controlnet_aux)."),
    "dw-ll_ucoco_384_bs5.torchscript.pt": hf("hr16/DWPose-TorchScript-BatchSize5", "dw-ll_ucoco_384_bs5.torchscript.pt",
                                             "(Custom Node) comfyui_controlnet_aux/ckpts/hr16/DWPose-TorchScript-BatchSize5", "Apache-2.0 (DWPose, yzd-v/DWPose)",
                                             "Pose-Schaetzer fuer DWPose (TorchScript, ohne onnxruntime)."),
    "seedvr2_3b_int8_convrot.safetensors": hf("Comfy-Org/SeedVR2", "diffusion_models/seedvr2_3b_int8_convrot.safetensors", "diffusion_models", "SeedVR2-Lizenz pruefen (Modellkarte)"),
    "seedvr2_ema_vae_fp16.safetensors": hf("Comfy-Org/SeedVR2", "vae/seedvr2_ema_vae_fp16.safetensors", "vae", "SeedVR2-Lizenz pruefen (Modellkarte)"),
    "RealESRGAN_x2plus.pth": {"kind": "url", "url": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth",
                              "folder": "upscale_models", "license": "BSD-3-Clause (Real-ESRGAN)", "size": 67061725,
                              "sha256": "49fafd45f8fd7aa8d31ab2a22d14d91b536c34494a5cfe31eb5d89c2fa266abb", "note": ""},
    "CIV_RealSkin__RealSkin.safetensors": {"kind": "manual", "folder": "loras", "license": "laut Civitai-Seite des Autors (nur privat nutzen)",
                                           "note": "LoRA 'RealSkin' fuer FLUX.2 Klein 9B von Civitai: Download nur im angemeldeten Browser, Datei als CIV_RealSkin__RealSkin.safetensors in den Ordner loras legen."},
    "CIV_HighDetail__HighDetail.safetensors": {"kind": "manual", "folder": "loras", "license": "laut Civitai-Seite des Autors (nur privat nutzen)",
                                               "note": "LoRA 'HighDetail' fuer FLUX.2 Klein 9B von Civitai: Download nur im angemeldeten Browser, Datei als CIV_HighDetail__HighDetail.safetensors in den Ordner loras legen."},
}


def hf_file(repo: str, path: str) -> dict:
    parent = path.rsplit("/", 1)[0] if "/" in path else ""
    url = f"{HF}api/models/{repo}/tree/main" + (f"/{parent}" if parent else "")
    with urllib.request.urlopen(url, timeout=30) as r:
        for t in json.load(r):
            if t.get("path") == path:
                return {"size": t["size"], "sha256": (t.get("lfs") or {}).get("oid", "")}
    raise SystemExit(f"{repo}/{path} nicht gefunden")


def main():
    manifest = json.loads((WF / "manifest.json").read_text("utf-8"))
    used = {}
    for w in manifest["workflows"]:
        for f in w["models"]:
            used.setdefault(f, []).append(w["id"])
    missing = sorted(set(used) - set(SOURCES))
    if missing:
        raise SystemExit("Quelle fehlt fuer: " + ", ".join(missing))
    out = []
    for fn, src in SOURCES.items():
        e = {"file": fn, "folder": src["folder"], "kind": src["kind"], "license": src["license"], "note": src.get("note", ""),
             "workflows": sorted(used.get(fn, []))}
        if src["kind"] == "hf":
            info = hf_file(src["repo"], src["path"])
            e.update(url=f"{HF}{src['repo']}/resolve/main/{src['path']}", page=f"{HF}{src['repo']}", **info)
        elif src["kind"] == "url":
            e.update(url=src["url"], page="https://github.com/xinntao/Real-ESRGAN", size=src["size"], sha256=src["sha256"])
        out.append(e)
    (WF / "models_catalog.json").write_text(json.dumps({"version": 1, "models": out}, indent=1, ensure_ascii=False) + "\n", "utf-8")
    total = sum(e.get("size", 0) for e in out)
    print(f"{len(out)} Eintraege, zusammen {total / 2**30:.1f} GB")


if __name__ == "__main__":
    main()
