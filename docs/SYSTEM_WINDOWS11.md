# System: Windows 11

Erfasst am 2026-11-29 (nur lesend, nichts installiert oder geändert). Ergänzt `docs/SYSTEM_CACHYOS.md`. Keine privaten IPs/NAS-Pfade; Benutzerverzeichnis als `%USERPROFILE%`.

## Betriebssystem
- Windows 11 Pro, Build 10.0.26300, 64-Bit (AMD64)
- Windows PowerShell 5.1.26100 (PowerShell 7 nicht geprüft); Sitzung ohne Administratorrechte
- Git 2.56.1 (Windows), GitHub CLI 2.106.0, Node.js 26.13.1, ffmpeg (winget), uv vorhanden

## Hardware
- CPU: AMD Ryzen 7 5700X, 8 Kerne / 16 Threads
- RAM: 63,9 GB
- GPU: NVIDIA GeForce RTX 3060 Ti, 8 GB VRAM, Treiber 610.62 (WDDM 32.0.16.1062); zusätzlich virtueller Parsec-Adapter
- CUDA/PyTorch-Funktion: **nicht geprüft** (nur Treiber/nvidia-smi gelesen)

## Speicher
| Laufwerk | Art | Frei / Gesamt |
|---|---|---|
| C: | lokal | 19,5 / 464,6 GB (knapp) |
| D: | lokal | 902,9 / 1863 GB |
| E: | lokal | 324,1 / 447,1 GB |
| G:, J:, K:, Z: | Netzlaufwerke (NAS) | je 3341 / 13035 GB |

Git-Klon: `D:\no0bz-reference-studio\code\no0bz-reference-studio` (lokal, **nicht** auf dem NAS). Der Ordner `D:\no0bz-reference-studio` ist nur der Oberordner und kein Git-Repo; er enthält `code\` (Klon) und `ComfyUI\` (neue Installation, siehe unten).

## Python
- `py`-Launcher: 3.14 (Standard, `C:\Program Files\Python314`), 3.14-32, 3.12, 3.11 (Benutzerinstallationen)
- Projekt-`.venv` (im Klon): Python 3.14.3, unabhängig von ComfyUI/Conda
- Hinweis: `docs/WINDOWS_FIRST_START.md` nennt Python 3.12; `setup.ps1 -PythonVersion 3.12` legt die venv damit an (nur bei neuer venv).
- Conda: `%USERPROFILE%\miniconda3` (Envs `comfyui` – torch 2.5.1+cu121, Python 3.11; `comfyui_h3` – torch 2.11.0+cu130) und `%USERPROFILE%\anaconda3` (Envs `comfyenv`, `wan2gp`; `comfyenv` mit torch 2.5.1). Nur Verzeichnisse gelesen, nichts ausgeführt.

## ComfyUI
Stand vor der Installation (2026-11-29): keine funktionsfähige Installation auf Windows (leerer Ordner, Gerüst unter `E:\ComfyUI-Easy-Install` ohne PyTorch/Modelle, nur ein Conda-Env-Bestand ohne ComfyUI-Quellcode). Diese Altbestände wurden **nicht** verändert.

### Neue Installation (vom Benutzer freigegeben, 2026-11-29)
- Pfad: `D:\no0bz-reference-studio\ComfyUI` (eigener Ordner, nicht im Git-Repo des Projekts)
- ComfyUI 0.46.0 (Commit 026ed50 vom 2026-11-28), `git clone --depth 1` von `comfyanonymous/ComfyUI`
- Eigene venv `venv\` mit Python 3.12.10 (unabhängig von Conda und der Projekt-`.venv`)
- PyTorch 2.11.0+cu128 (Index `download.pytorch.org/whl/cu128`), CUDA verfügbar: ja, Gerät RTX 3060 Ti (8 GB)
- Custom Nodes: `ComfyUI-GGUF` (city96, Commit 6ea2651 vom 2026-01-12, vom Benutzer freigegeben; `gguf` 0.19.0 und `protobuf` in der ComfyUI-venv). Nodes `UnetLoaderGGUF`, `CLIPLoaderGGUF` u. a. werden geladen und sehen `qwen-image-edit-2511-Q5_K_M.gguf`.
- Test: Start mit `--listen 127.0.0.1 --port 8188`, `/system_stats` und `/object_info` antworten, danach wieder beendet. Kein Workflow ausgeführt.
- Hinweis: Das Log nennt für Windows erzwungenen Single-GPU-Modus (harmlos, eine GPU).

### Modelle (NAS-Modellordner, nur lesend eingebunden)
`extra_model_paths.yaml` in der ComfyUI-Installation verweist auf den Modellordner `models` des NAS (Laufwerk G:). Es wird nichts kopiert oder heruntergeladen. `diffusion_models` umfasst auch `unet`, `text_encoders` auch `clip`.

Für die Zielmodelle des Projekts vorhanden und in ComfyUI sichtbar:
| Zweck | Datei |
|---|---|
| FLUX.2 Klein 4B | `flux-2-klein-4b-fp8.safetensors` (diffusion_models), `flux2-vae.safetensors` (vae), `qwen_3_4b.safetensors` (text_encoders) |
| Qwen-Image-Edit-2511 | `qwen-image-edit-2511-Q5_K_M.gguf` (diffusion_models), `qwen_2.5_vl_7b_fp8_scaled.safetensors` (text_encoders), `qwen_image_vae.safetensors` (vae) |
| Zusätzlich | `flux1-dev-kontext_fp8_scaled`, `flux1-fill-dev` (Inpainting), `flux1-redux-dev` (style_models), `sam_vit_b_01ec64.pth` (sams) |

Offen: Die Passung der Text-Encoder zu den Modellen ist noch nicht per Workflow getestet. Weitere Custom Nodes nur nach Freigabe.

## Nachtrag 2026-12-02
Mit Freigabe zusaetzlich installiert: `comfyui-krea2edit` (lbouaraba, 13ef60f), `comfyui-frame-interpolation` (Fannovel16, 26545cc; `rife49.pth` aus dessen GitHub-Release), `comfyui_nvidia_rtx_nodes` (Comfy-Org, 38d790d), Pakete `nvidia-vfx` 0.2.0.0 und `opencv-contrib-python` 5.1.0.95. `install.py` der Nodes wurde nicht ausgefuehrt.
