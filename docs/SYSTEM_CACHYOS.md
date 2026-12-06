# System CachyOS (ermittelt am 2026-11-29)

| Bereich | Wert |
|---|---|
| OS | CachyOS Linux, Kernel 7.3.6-3-cachyos, x86_64 |
| CPU | 16 logische Kerne (Modellname nicht erfasst) |
| RAM | 62 GiB |
| GPU | NVIDIA GeForce RTX 3060 Ti, 8192 MiB VRAM, Treiber 620.73.04 |
| Python | System 3.13.9 (Anaconda `python3` im PATH; `/usr/bin/python3` vorhanden) |
| Conda | Anaconda im Home-Verzeichnis, u. a. Umgebung `comfyui` |
| Git | 2.56.1 |
| Node/npm | v26.13.1 / 12.2.3 (npx für ccusage verfügbar) |
| gh | nicht installiert |
| Speicher | /home: 1,9 TB, ca. 712 GB frei |
| ComfyUI (Bestand) | `~/ComfyUI_MiniMaxH3/ComfyUI` (unverändert, nur Modellquelle); Conda-Env `comfyui` unberührt |
| ComfyUI (neu) | `~/no0bz-reference-studio-comfyui/ComfyUI`, siehe unten |
| Projektordner | `~/code/no0bz-production-studio` (bis 2026-12-06 `~/code/no0bz-reference-studio`; der alte Name bleibt als Link darauf, weil Bildprotokolle in `Bilder/Data/` absolute Altpfade enthalten) |

CUDA-/PyTorch-Version, ComfyUI-Version, Modelle und Custom Nodes wurden **noch nicht** untersucht (Phase 1).

## Neue ComfyUI-Installation (vom Benutzer freigegeben, 2026-11-29)
- Pfad: `~/no0bz-reference-studio-comfyui/ComfyUI` (nicht im Git-Repo); eigene venv `~/no0bz-reference-studio-comfyui/venv`
- ComfyUI 0.46.0 (Commit 026ed50 vom 2026-11-28), `git clone --depth 1` von `comfyanonymous/ComfyUI`
- Python 3.11.18 (`/usr/bin/python3.11`), unabhängig von Conda und der Projekt-venv
- PyTorch 2.11.0+cu128; CUDA verfügbar, Gerät RTX 3060 Ti (8 GB)
- Custom Node `ComfyUI-GGUF` (city96, Commit 6ea2651 vom 2026-01-12), `gguf` 0.19.0 in der venv
- Start: `scripts/linux/start_comfyui.sh` (liest `config/local.toml` `[comfyui]`, Vorrang haben `COMFYUI_DIR`/`COMFYUI_HOST`/`COMFYUI_PORT`; Standardpfad wie oben, 127.0.0.1:8188; weitere Argumente gehen an ComfyUI). Getestet: Start, API antwortet, beendet.
- Test: Start auf Port 8199, `/system_stats` und `/object_info` antworten; danach beendet. Kein Workflow ausgeführt.

### Modelle (nur lesend eingebunden, nichts kopiert/geladen)
`extra_model_paths.yaml` (in der ComfyUI-Installation, nicht versioniert) verweist auf `~/ComfyUI_MiniMaxH3/ComfyUI/models/`. `diffusion_models` umfasst auch `unet`, `text_encoders` auch `clip`. Das NAS wurde nicht benötigt.
In ComfyUI sichtbar bestätigt: `flux-2-klein-4b-fp8.safetensors`, `qwen_3_4b.safetensors`, `flux2-vae.safetensors`, `qwen-image-edit-2511-Q5_K_M.gguf` (über `UnetLoaderGGUF`). Weitere vorhanden: `qwen_2.5_vl_7b_fp8_scaled`, `qwen_image_vae`, `flux1-dev-kontext_fp8_scaled`, `flux1-fill-dev`, `flux1-redux-dev`, `sam_vit_b_01ec64.pth`.
Offen: Passung der Text-Encoder zu den Modellen ist noch nicht per Workflow getestet. Im Bestand liegen 0-Byte-`.download.lock`-Dateien (unverändert gelassen).
