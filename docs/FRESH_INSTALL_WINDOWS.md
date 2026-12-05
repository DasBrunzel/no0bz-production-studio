# Frischinstallation unter Windows 11 (RTX 5070 Ti, 16 GB VRAM)

Ziel: ein Windows-11-PC ohne bisherige KI-Werkzeuge. Am Ende laufen ComfyUI, die Studio-Oberfläche und die Modelle für Bild und Video.

Stand: 2026-12-05, Repo-Stand `f44e09f`. Quellen: `workflows/models_catalog.json`, `workflows/manifest.json`, `docs/WINDOWS_FIRST_START.md`, `docs/SYSTEM_WINDOWS11.md`, `scripts/windows/*.ps1`.

**Ehrlicher Hinweis vorab:** Die Windows-Skripte des Projekts sind noch nicht auf einem frischen Windows-Rechner getestet. Die Schritte unten sind aus den Dateien und dem bisherigen Windows-Test abgeleitet. Die RTX 5070 Ti (Blackwell) ist im Projekt noch nicht geprüft; der Abschnitt „Prüfung der Grafikkarte“ ist deshalb Pflicht.

---

## 0. Annahmen und Platzbedarf

**Annahmen:** Windows 11 Pro oder Home, aktuelle NVIDIA-Grafiktreiber, kein Claude und kein ComfyUI vorhanden. Der Rechner hat **mindestens 32 GB RAM, besser 64 GB**. Das ist nicht gemessen, sondern eine Empfehlung: Die Video-Modelle sind je 20 bis 40 GB groß und laufen mit Auslagerung in den Arbeitsspeicher. Im Projekt-Test (CachyOS, 64 GB RAM) hat ein 12-s-Video den Rechner an die RAM-Grenze gebracht.

**Laufwerk:** Nicht `C:` nehmen, wenn es knapp ist. Einplanen:

| Ausbaustufe | Inhalt | Speicher (Modelle) |
|---|---|---|
| Stufe 1 | Qwen-Image-Edit 2511 + FLUX.2 Klein 4B | ca. 39 GB |
| Stufe 2 | + Qwen Image 2.1 + FLUX.2 Klein 9B | ca. 75 GB (kumuliert) |
| Stufe 3 | + MiniMax H3 Image (Bild) | ca. 118 GB (kumuliert) |
| Stufe 4 | + Video (H3 Ref2VA, LTX-2.3 Upscaler) | ca. 190 GB (kumuliert) |
| Zusatz | SeedVR2, SAM 3.1, Krea 2 Identity, weitere LoRAs | ca. 9 GB |

Dazu ComfyUI mit Python-Umgebung (ca. 10 GB), Ergebnisse und Reserve. **Empfehlung: mindestens 250 GB frei auf einem Laufwerk außerhalb von C:.** Die Stufen 1 und 2 reichen für den Anfang.

Die Größen stammen aus dem Modellkatalog. Die Text-Encoder der Stufen 3 und 4 sind teils gemeinsam; sie werden nicht doppelt gezählt, aber der Katalog führt sie je Workflow.

---

## 1. Prüfung der Grafikkarte (vor allem anderen)

Nach Installation des NVIDIA-Treibers in PowerShell:

```powershell
nvidia-smi
```

Erwartet: Eintrag „NVIDIA GeForce RTX 5070 Ti“, 16 GB Speicher, eine Treiberversion und „CUDA Version“. Erscheint die Karte nicht, zuerst den Treiber aktualisieren.

Die 5070 Ti ist eine Blackwell-Karte. Das bedeutet: PyTorch muss mit CUDA 12.8 oder neuer gebaut sein. Der Projekt-Test lief mit `torch 2.11.0+cu128` auf einer RTX 3060 Ti; ob das auf der 5070 Ti ohne Änderung läuft, ist nicht geprüft. Die Prüfung in Abschnitt 4 zeigt es.

---

## 2. Windows-Grundausstattung (PowerShell, einmalig)

```powershell
winget install --id Git.Git -e
winget install --id GitHub.cli -e
winget install --id Python.Python.3.12 -e
winget install --id Gyan.FFmpeg -e
```

- **Git** und **GitHub CLI**: Klonen des privaten Repositories.
- **Python 3.12**: für ComfyUI und die Studio-Oberfläche. Die ComfyUI-Umgebung ist im Projekt mit 3.12 getestet.
- **FFmpeg**: wird für die Gesichtskorrektur von Clips gebraucht. Nicht für Bilder.
- **Node.js** ist für den Betrieb **nicht nötig**: Das gebaute Frontend liegt im Repo (`ui/static/`). Node braucht nur, wer die Oberfläche selbst neu baut.

PowerShell danach schließen und neu öffnen.

**Claude / Claude Code:** Nicht nötig, um das Studio zu betreiben. Die Entwicklung des Projekts ist mit Claude Code gedacht (siehe `CLAUDE.md`). Ohne Claude lassen sich Änderungen nur von Hand machen.

---

## 3. GitHub-Anmeldung und Repository klonen

```powershell
gh auth login
```
Wahl: GitHub.com → HTTPS → Browser-Anmeldung. Danach Git-Identität setzen (Name und E-Mail frei wählbar):

```powershell
git config --global user.name "Dein Name"
git config --global user.email "du@example.com"
```

Klonen in einen eigenen Ordner, nicht auf das NAS (das NAS ist nie Git-Arbeitsverzeichnis):

```powershell
mkdir D:\no0bz -ErrorAction SilentlyContinue
cd D:\no0bz
gh repo clone DasBrunzel/no0bz-production-studio no0bz-production-studio
cd no0bz-production-studio
git config core.autocrlf false
git config core.eol lf
git config pull.ff only
```

Das Repository ist privat. Für den Klon braucht der Benutzer Zugriff auf `DasBrunzel/no0bz-production-studio`.

---

## 4. ComfyUI installieren

ComfyUI ist **nicht** im Repo. Die Version, mit der das Projekt getestet wurde, ist ComfyUI 0.46.0 (Commit `026ed50`).

```powershell
cd D:\no0bz
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI
git checkout 026ed50
py -3.12 -m venv venv
.\venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
python -m pip install -r requirements.txt
```

**Prüfung PyTorch auf der 5070 Ti** (mit aktivierter venv):

```powershell
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0)); print(torch.cuda.get_arch_list())"
```

Erwartet: `True`, „NVIDIA GeForce RTX 5070 Ti“, und die Liste der Architekturen enthält `sm_120`. Fehlt `sm_120` oder ist `CUDA` nicht verfügbar, PyTorch mit einem neueren CUDA-Index neu installieren (Befehl von pytorch.org für die aktuelle CUDA-Version) und den Test wiederholen. **Nicht weiter machen, bevor dieser Test grün ist.**

Start-Test von ComfyUI:

```powershell
python main.py --listen 127.0.0.1 --port 8188
```

Im Browser `http://127.0.0.1:8188` öffnen. Mit Strg+C beenden.

---

## 5. ComfyUI-Erweiterungen (Custom Nodes)

Die Workflows des Projekts brauchen diese Erweiterungen. Jede in `ComfyUI\custom_nodes\` klonen und auf den genannten Stand setzen:

```powershell
cd D:\no0bz\ComfyUI\custom_nodes
git clone https://github.com/city96/ComfyUI-GGUF.git
cd ComfyUI-GGUF ; git checkout 6ea2651 ; cd ..
git clone https://github.com/lbouaraba/comfyui-krea2edit.git
cd comfyui-krea2edit ; git checkout 13ef60f ; cd ..
git clone https://github.com/Fannovel16/comfyui_frame_interpolation.git comfyui-frame-interpolation
cd comfyui-frame-interpolation ; git checkout 26545cc ; cd ..
git clone https://github.com/Comfy-Org/comfyui_nvidia_rtx_nodes.git
cd comfyui_nvidia_rtx_nodes ; git checkout 38d790d ; cd ..
```

Die Repository-Adressen sind aus den Projektnotizen abgeleitet (Autor-Name + Projektname). **Vor dem Klonen prüfen**, ob die Adresse zum genannten Autor passt. Die Commits stammen aus dem Windows-Test vom 2026-12-02.

Pakete in die ComfyUI-venv (aktiviert):

```powershell
python -m pip install nvidia-vfx==0.2.0.0 opencv-contrib-python==5.1.0.95
```

**RIFE-Modell** (Zwischenbilder für Video) von der Release-Seite des Erweiterungsprojekts holen und ablegen unter:

`D:\no0bz\ComfyUI\custom_nodes\comfyui-frame-interpolation\ckpts\rife\rife49.pth`

Die `install.py` der Erweiterungen wird nicht ausgeführt (laut Projektnotiz so getestet).

**Noch nicht sicher benannt:** Die Workflows für SeedVR2 (Hochskalierung), SAM 3.1 (Maskierung), LTX-2.3 (Video) und die Video-Helfer brauchen weitere Erweiterungen. Ihre Paketnamen und Commits sind im Projekt nicht vollständig festgehalten. Nach dem Start prüft die Studio-Oberfläche unter „Modelle“ fehlende Dateien; fehlende Knoten zeigt ComfyUI beim Laden eines Workflows rot an. Wer einen Workflow ausführt, sieht die Namen dort. Diese Pakete werden **nicht** ohne Rückfrage installiert.

---

## 6. Projekt-Studio einrichten

```powershell
cd D:\no0bz\no0bz-production-studio
powershell -ExecutionPolicy Bypass -File scripts\windows\setup.ps1
powershell -ExecutionPolicy Bypass -File scripts\windows\diagnose.ps1
```

`setup.ps1` legt nur die Projekt-`.venv` an und kopiert `config\local.example.toml` nach `config\local.toml`. Danach die Abhängigkeiten installieren:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-ui.txt
```

Optional (für Bilderkennung und Gesichtsvergleich, je ca. 280 MB Modelle, nur nach Klick in der Oberfläche):

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-classify.txt
.venv\Scripts\python.exe -m pip install -r requirements-qc.txt
```

**`config\local.toml`** anpassen:

```toml
[comfyui]
install_dir = "D:/no0bz/ComfyUI"
host = "127.0.0.1"
port = 8188

[paths]
data_dir = "D:/no0bz/studio-daten"

[ui]
port = 8765
```

Schrägstriche sind unter Windows erlaubt. Keine Passwörter in diese Datei schreiben. `reference_dirs` bleibt leer, bis Referenzordner angelegt sind.

**Start der Oberfläche:**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\windows\start.ps1
```

Danach `http://127.0.0.1:8765` öffnen. Die Oberfläche startet ComfyUI **nicht** selbst über `start.ps1`; das geschieht über die ComfyUI-Steuerung in der Oberfläche (Einstellungen, ComfyUI-Startparameter).

**Bekannte Lücken:** `start.ps1` ist vorhanden, `stop.ps1` und `update.ps1` sind noch Platzhalter (Exit-Code 2). Die Windows-Skripte sind noch nicht auf einem frischen Rechner durchlaufen.

---

## 7. Modelle herunterladen

**Zielordner:** `D:\no0bz\ComfyUI\models\<Ordner>\<Datei>`. Die Ordnernamen entsprechen dem Katalog (`diffusion_models`, `text_encoders`, `vae`, `loras`, `checkpoints`, `upscale_models`, `latent_upscale_models`). Unterordner aus dem Katalog bleiben erhalten (z. B. `loras\krea2\`).

**Bequemer Weg:** Nach dem Start der Oberfläche unter **Modelle** den Download-Katalog öffnen. Dort stehen je Modell Größe, Ordner, Lizenz, Quelle und Status. Filter „Nur fehlende“. Downloads starten erst nach Rückfrage mit Datei, Größe, Quelle, Ziel und Lizenz. Die Pruefsumme wird nur geprüft, wenn der Katalog eine hat.

**Alternativ** per Terminal, Beispiel für Stufe 1:

```powershell
cd D:\no0bz\ComfyUI\models
curl.exe -L -o diffusion_models\qwen-image-edit-2511-Q5_K_M.gguf https://huggingface.co/unsloth/Qwen-Image-Edit-2511-GGUF/resolve/main/qwen-image-edit-2511-Q5_K_M.gguf
```

(Verzeichnisse vorher anlegen, falls sie fehlen.) Die übrigen URLs stehen in `workflows/models_catalog.json` im Feld `url`.

### Stufe 1: Bild-Standard (Qwen-Edit und FLUX.2 Klein 4B), ca. 39 GB

| Datei | Zielordner | Größe | Lizenz |
|---|---|---|---|
| `qwen-image-edit-2511-Q5_K_M.gguf` | `diffusion_models` | 15,4 GB | Apache-2.0 |
| `qwen_2.5_vl_7b_fp8_scaled.safetensors` | `text_encoders` | 9,4 GB | Apache-2.0 |
| `qwen_image_vae.safetensors` | `vae` | 0,25 GB | Apache-2.0 |
| `Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors` | `loras` | 0,85 GB | Apache-2.0 |
| `qwen-image-edit-2511-multiple-angles-lora.safetensors` | `loras` | 0,30 GB | Apache-2.0 |
| `flux-2-klein-4b-fp8.safetensors` | `diffusion_models` | 4,1 GB | Apache-2.0 |
| `flux2-vae.safetensors` | `vae` | 0,34 GB | FLUX.2 [dev] Non-Commercial (VAE) |
| `qwen_3_4b.safetensors` | `text_encoders` | 8,0 GB | Apache-2.0 (Qwen3) |

Quellen: `huggingface.co` (Comfy-Org, unsloth, lightx2v, fal, black-forest-labs). Die URLs stehen im Katalog.

### Stufe 2: + Qwen Image 2.1 und FLUX.2 Klein 9B, ca. 36 GB

| Datei | Zielordner | Größe | Lizenz |
|---|---|---|---|
| `qwen_image_2.1_int8_convrot.safetensors` | `diffusion_models` | 7,3 GB | Qwen Research (**nicht kommerziell**) |
| `qwen3vl_8b_int8_convrot.safetensors` | `text_encoders` | 9,4 GB | Qwen Research |
| `qwen_image_2.1_vae_bf16.safetensors` | `vae` | 0,68 GB | Qwen Research |
| `bfs_body_swap_v1.0_qwen_2.1.safetensors` | `loras` | 0,21 GB | MIT, nur mit Zustimmung der abgebildeten Personen |
| `flux-2-klein-9b-Q8_0.gguf` | `unet` | 10,2 GB | FLUX Non-Commercial (**nur privat**) |
| `qwen_3_8b_fp8mixed.safetensors` | `text_encoders` | 8,7 GB | Apache-2.0 (Qwen3) |

Die 9B-Variante nutzt dieselbe `flux2-vae` wie Stufe 1.

**Manuell** (nur über den angemeldeten Civitai-Browser, nicht automatisch), zu Stufe 2 gehörig:
- `qwen-image-2.1-consistency.safetensors` → `loras`
- `qwen-image-2.1-outfit-swap.safetensors` → `loras`
- `PULPKHOR.safetensors` → `loras` (Stil-LoRA Klein 9B)
- `CIV_RealSkin__RealSkin.safetensors` und `CIV_HighDetail__HighDetail.safetensors` → `loras` (für Klein 9B)

### Stufe 3: MiniMax H3 Image (Bild), ca. 43 GB

| Datei | Zielordner | Größe | Lizenz |
|---|---|---|---|
| `minimax_h3_image_pruned_w4a8.safetensors` | `diffusion_models` | 12,5 GB | MiniMax H3 Community License |
| `qwen3vl_32b_minimax_h3_int8_convrot.safetensors` | `text_encoders` | 27,1 GB | MiniMax H3 Community License |
| `minimax_h3_image_vae_fp16.safetensors` | `vae` | 1,2 GB | MiniMax H3 Community License |
| `minimax_h3_pdmd_2nfe_comfyui.safetensors` | `loras` | 2,0 GB | Modellseite prüfen (Fast-LoRA) |
| `h3_image_character_swap_v1.safetensors` | `loras` | 0,16 GB | Community License (prüfen) |

Hinweis: Die Stufe-3-Dateien mit `int8` (ca. 21 GB Modell) sind für 16 GB VRAM nicht vorgesehen. Die `w4a8`-Variante ist die passende. H3 Image mit 5 Referenzen ist auf 8 GB grenzwertig; mit 16 GB sollte es gehen, ist aber nicht getestet.

Krea 2 Identity Edit (1,8 GB, `loras\krea2\krea2_identity_edit_v2.safetensors`, Lizenz im Repository prüfen) gehört zur Krea-2-Gruppe. Den Krea-2-Turbo-Checkpoint und den Qwen3-VL-4B-Encoder nennt der Katalog als **manuell, ohne Quelle**: Sie lagen im bisherigen Rechner, eine Download-Adresse ist nicht hinterlegt. Ohne sie funktionieren die Krea-2-Workflows nicht.

### Stufe 4: Video (MiniMax H3 Ref2VA und LTX-2.3), ca. 69 GB ohne gemeinsame Text-Encoder

| Datei | Zielordner | Größe |
|---|---|---|
| `minimax_h3_ref2va_pruned_int8_convrot.safetensors` | `diffusion_models` | 21,0 GB |
| `minimax_h3_video_vae_fp16.safetensors` | `vae` | 5,2 GB |
| `minimax_h3_audio_vae_fp32.safetensors` | `vae` | 0,61 GB |
| `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors` | `loras` | 2,0 GB |
| `LTX2.3/ltx-2.3-22b-distilled-1.1_transformer_only_int8_convrot.safetensors` | `diffusion_models` | 21,5 GB |
| `gemma_3_12B_it_fp8_scaled.safetensors` | `text_encoders` | 13,2 GB |
| `ltx-2.3_text_projection_bf16.safetensors` | `text_encoders` | 2,3 GB |
| `LTX23_video_vae_bf16.safetensors` | `vae` | 1,5 GB |
| `LTX23_audio_vae_bf16.safetensors` | `vae` | 0,36 GB |
| `ltx-2.3-spatial-upscaler-x2-1.1.safetensors` | `latent_upscale_models` | 1,0 GB |

Hinweis: Die Video-Workflows laufen auf 16 GB VRAM mit Auslagerung. Der Projekt-Test (8 GB Karte) hat gezeigt, dass Video nur mit viel RAM stabil läuft. Mit 16 GB VRAM und 64 GB RAM ist das realistisch; nicht getestet.

### Zusatz (optional)

| Datei | Zielordner | Größe | Bemerkung |
|---|---|---|---|
| `seedvr2_3b_int8_convrot.safetensors` | `diffusion_models` | 3,5 GB | Hochskalierung Einzelbilder |
| `seedvr2_ema_vae_fp16.safetensors` | `vae` | 0,50 GB | |
| `RealESRGAN_x2plus.pth` | `upscale_models` | 0,07 GB | BSD-3, Download von GitHub |
| `sam3.1_multiplex_fp16.safetensors` | `checkpoints` | 1,75 GB | Lizenz Meta, Modellkarte prüfen |
| `minimax_h3/minimax_h3_turbo_4step_ema_ckpt850_pruned_comfyui.safetensors` | `loras` | 0,62 GB | Alternative zur v0.1-LoRA, nicht Standard |
| `gmsspritesheet1.safetensors` | `loras` | 0,17 GB | Nur Spritesheets, FLUX.1-dev Non-Commercial |

---

## 8. Lizenz- und Inhaltsregeln

- **Nicht kommerziell:** Qwen Research (2.1), FLUX.2 Non-Commercial (9B, VAE), Krea-Community. Für privaten Gebrauch.
- **Projektentscheidung:** Klein 9B und die Civitai-LoRAs nur privat und nicht kommerziell.
- **Inhalte:** Erwachsenen-Inhalt nur mit erfundenen Erwachsenen; nie mit Fotos realer Personen; nie mit Kindern. Details in `docs/CONTENT_POLICY.md`.
- **Kein LoRA-Training** (Entscheidung des Benutzers).

---

## 9. Erster Funktionstest (Reihenfolge)

1. `nvidia-smi` zeigt die 5070 Ti (Abschnitt 1).
2. PyTorch-Test mit `sm_120` (Abschnitt 4).
3. ComfyUI startet und zeigt die Erweiterungen ohne rote Knoten (Abschnitt 4 und 5).
4. `diagnose.ps1` im Projekt läuft ohne Fehler (Abschnitt 6).
5. Studio starten, unter **Modelle** den Katalog „Nur fehlende“ prüfen; für Stufe 1 sollte nichts mehr fehlen.
6. Erster Bildauftrag: Engine Qwen-Edit 2511, eine Referenz, 9:16, ein Bild. Zur Orientierung: Im Projekt-Test (8 GB Karte) dauerte Qwen-Edit ca. 1 bis 1,5 min je Bild; auf 16 GB nicht gemessen.
7. Ergebnis in der Galerie prüfen; **kein Bild wird automatisch freigegeben**, das passiert nur per Klick.

Jede Abweichung in `docs/knowledge/modelltests.md` eintragen, wie in `CLAUDE.md` vorgeschrieben.

---

## 10. Typische Probleme

| Problem | Ursache (wahrscheinlich) | Lösung |
|---|---|---|
| `CUDA verfügbar: False` | PyTorch ohne sm_120 oder falsches CUDA | Abschnitt 4, neu installieren |
| Modell „fehlt“ obwohl heruntergeladen | falscher Unterordner | Katalog-Ordner exakt übernehmen |
| Nicht genug Speicher beim Video | RAM zu klein | Video kürzer; RAM ausbauen |
| Setup-Skript bricht ab | Python fehlt oder `.venv` unvollständig | `winget` prüfen; `.venv` nicht automatisch löschen, Hinweis im Skript befolgen |
| Laufwerk C: läuft voll | Modelle auf C: | Pfade in `config\local.toml` auf D: setzen |

---

## 11. Was nicht gemacht wird

- Keine automatische Installation großer Modelle oder Erweiterungen ohne Freigabe.
- Keine Änderungen an bestehenden ComfyUI- oder Conda-Umgebungen anderer Programme.
- Keine Passwörter oder Tokens in `config\local.toml`.
- Keine Ausgabe in ein öffentliches Repository.
