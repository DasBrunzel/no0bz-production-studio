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

Git-Klon: `D:\no0bz-reference-studio\code\no0bz-reference-studio` (lokal, **nicht** auf dem NAS). Der Ordner `D:\no0bz-reference-studio` ist nur der Oberordner und kein Git-Repo; er enthält `code\` (Klon) und einen leeren Ordner `ComfyUI\`.

## Python
- `py`-Launcher: 3.14 (Standard, `C:\Program Files\Python314`), 3.14-32, 3.12, 3.11 (Benutzerinstallationen)
- Projekt-`.venv` (im Klon): Python 3.14.3, unabhängig von ComfyUI/Conda
- Hinweis: `docs/WINDOWS_FIRST_START.md` nennt Python 3.12; `setup.ps1 -PythonVersion 3.12` legt die venv damit an (nur bei neuer venv).
- Conda: `%USERPROFILE%\miniconda3` (Envs `comfyui` – torch 2.5.1+cu121, Python 3.11; `comfyui_h3` – torch 2.11.0+cu130) und `%USERPROFILE%\anaconda3` (Envs `comfyenv`, `wan2gp`; `comfyenv` mit torch 2.5.1). Nur Verzeichnisse gelesen, nichts ausgeführt.

## ComfyUI (nur lesend untersucht)
**Ergebnis: keine funktionsfähige ComfyUI-Installation auf Windows.** Port 8188 wird nicht belegt.

| Fundort | Befund |
|---|---|
| `D:\no0bz-reference-studio\ComfyUI` | leer (in `config\local.toml` als geplanter Pfad eingetragen) |
| `E:\ComfyUI-Easy-Install\ComfyUI-Easy-Install` | Gerüst: ComfyUI 0.34.0, eingebettetes Python vorhanden, **ohne** PyTorch, **keine** Custom Nodes, Modellordner leer, keine Startskripte. Unvollständig/nicht lauffähig. |
| `%USERPROFILE%\Documents\ComfyUI` | nur Ordner `models` |
| Conda-Envs `comfyui`, `comfyui_h3`, `comfyenv` | Python-Umgebungen mit PyTorch, aber ohne zugeordneten ComfyUI-Quellcode gefunden |

Linux (CachyOS) besitzt die vorhandene ComfyUI-Installation; unter Windows ist eine Entscheidung nötig (siehe `PROJECT_STATUS.md`). Keine Installation ohne Freigabe.
