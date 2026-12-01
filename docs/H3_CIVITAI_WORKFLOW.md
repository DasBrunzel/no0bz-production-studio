# Civitai-Workflow "MiniMax H3 Ref2VA | All Inputs + Turbo + LTX 2.3 Upscaler + NVIDIA VSR + Interpolation" (LatentHeart, v0.1 Beta)

Stand 2026-12-01, CachyOS, RTX 3060 Ti 8 GB, 62 GB RAM. Quelle: vom Benutzer geladene Originaldatei (UI-Format, 6 Untergraphen). Lizenz der Modelle:
**MiniMax H3 Community License** (Civitai-Seite nennt Ausschluss von EU, UK, Korea, USA fuer die Gewaehrung); LTX-2.3 und Gemma: Lizenz der Modellkarten pruefen.

## Aufbau (Gruppen im Graphen)
1. **Referenzen** (9 Bilder, 3 Videos, 3 Audios, jeweils per Gruppen-Schalter): `MiniMaxH3ReferenceToVideo` (Core-Node), Prompt im H3-Format.
2. **Hauptsampler** (Untergraph): H3 Ref2VA, bei Turbo mit LoRA `minimax_h3_turbo_4step_ema_ckpt850_pruned_comfyui`, sonst 20 Schritte res_multistep; liefert Bild + Ton (Audio-VAE).
3. **LTX2.3 Upscaler** (Untergraph): Clip mit LTX-Video-VAE kodieren → `LTXVLatentUpsampler` (x2) → `LTXVAddGuide` (Leitbild, Staerke 0,8) → 3 Schritte euler/beta, Denoise 0,3, mit dem **LTX-2.3-22B-Distilled** (int8) und Gemma-3-12B als Textencoder; Ton unveraendert → `LTXVTiledVAEDecode`.
4. **Interpolator**: RIFE VFI (rife49, x2). 5. **Nvidia VSR**: `RTXVideoSuperResolution` (nur RTX, Faktor aus gewaehlter Zielhoehe). 6. Ausgabe: VHS VideoCombine (AV1 nvenc).

## Benoetigte Modelle (alle in der alten Installation vorhanden, Ausnahme siehe unten)
| Datei | Groesse | Rolle |
|---|---|---|
| minimax_h3_ref2va_pruned_int8_convrot | 21 GB | H3 Ref2VA (im Studio schon im Einsatz) |
| qwen3vl_32b_minimax_h3_nvfp4_awq | – | Textencoder der Vorlage; **nicht vorhanden**, ersetzt durch `..._int8_convrot` (27 GB, wie der Benutzer in seiner Fassung) |
| minimax_h3_video_vae_fp16 / minimax_h3_audio_vae_fp32 | 5,2 / 0,6 GB | VAEs H3 |
| minimax_h3_turbo_4step_ema_ckpt850_pruned_comfyui (LoRA, `loras/minimax_h3/`) | 0,62 GB | Turbo (HF drbaph/MiniMax-H3-Turbo-Lora-ComfyUI) |
| ltx-2.3-22b-distilled-1.1_transformer_only_int8_convrot (`diffusion_models/LTX2.3/`) | 21,5 GB | LTX-Upscaler |
| gemma_3_12B_it_fp8_scaled, ltx-2.3_text_projection_bf16 | 13,2 / 2,3 GB | Textencoder LTX |
| LTX23_video_vae_bf16, LTX23_audio_vae_bf16 | 1,5 / 0,4 GB | VAEs LTX |
| ltx-2.3-spatial-upscaler-x2-1.1 (`latent_upscale_models`) | 1,0 GB | Latent-Upscaler |
| rife49.pth | 21 MB | Interpolation (liegt im Custom Node der alten Installation) |

## Benoetigte Custom Nodes und Studio-Stand
Fast alles sind **Core-Nodes** (MiniMax, LTXV*, Switch, Math): im Studio-ComfyUI ohne Zusatz nutzbar. Nur fuer die Oberflaeche des Originals noetig, fuer den Studio-Weg ersetzt:
rgthree, easy-use, KJNodes (Get/Set, ImageResize, VAELoaderKJ), Impact, LayerStyle (PurgeVRAM), pysssss, CRT, RES4LYF → nicht noetig; `LTXVTiledVAEDecode` (ComfyUI-LTXVideo) → durch Core-`VAEDecodeTiled` ersetzt.
**Installiert (Freigabe des Benutzers 2026-12-01):** `comfyui-frame-interpolation` (RIFE), `comfyui_nvidia_rtx_nodes` + Python-Paket `nvidia-vfx` 0.2 (Torch unveraendert). **Noch nicht installiert:** `ComfyUI-VideoHelperSuite` (nur fuer Video/Audio-Referenzen, siehe offene Punkte).
Aenderung am Studio-ComfyUI: `extra_model_paths.yaml` bindet jetzt zusaetzlich `latent_upscale_models` der alten Installation lesend ein (ComfyUI neu gestartet, mit Freigabe).

## Machbarkeit auf 8 GB (gemessen, Details in `docs/knowledge/modelltests.md`)
| Teil | Ergebnis |
|---|---|
| Ref2VA + Turbo (ema_ckpt850) + Ton, 6 Referenzen, 640x352, 56 Bilder | laeuft, 128 s |
| LTX-Upscaler x2 (640x352 → 1280x704, 49 Bilder, mit Ton) | laeuft, 98 s |
| Beides in einem Studio-Workflow (`h3.ref2video_hd.N`) | laeuft: kalt 427 s, zweiter Lauf 527 s (Modellwechsel 21 GB + 21 GB, Parallellast) |
| RIFE-Interpolation x2 | laeuft, 6 s (1280x704, 49 Bilder) |
| NVIDIA VSR x2 (ULTRA) | **laeuft unter Linux**, 6 s (1280x704 → 2560x1408) |
| Alles in einem Studio-Workflow (`h3.ref2video_full.N`) | laeuft: 209 s, 2560x1408, 97 Bilder, 48 fps, mit Ton |
| Audio-/Video-Referenzen | Workflow-seitig moeglich (`ref_audios`, `ref_videos`), im Studio fehlt der Upload fuer Audio/Video |

## Im Studio eingebaut
Workflows `h3.ref2video_hd.2` bis `.5` (HD + Ton) und `h3.ref2video_full.2` bis `.5` (zusaetzlich RIFE x2 und VSR x2; 2560x1408, 48 fps) (Manifest, `scripts/make_test_workflows.py::h3_video_hd`), Variablen `VID_W`, `VID_H`, `FRAMES`; Ausgabe: Clip 2x der Basisgroesse mit Ton + Standbild. Testwerkzeuge: `scripts/r2v_test.py` (--lora, --sound), `scripts/ltx_refine_test.py`. Hinweis: der LTX-Schritt schneidet die Bildzahl auf 8k+1 (56 → 49).

## Einstellungen des Benutzers (10 s, 6 Referenzen, Audio-Referenz) – Stand
Alles laeuft mit **Torch 2.14+cu130** (neue Umgebung `venv-cu130-t214` neben der Studio-`venv`, `--lowvram`; `scripts/linux/start_comfyui.sh` waehlt sie automatisch): Ref2VA 10 s + Audio-Referenz 144 s, LTX-Upscaler 10 s 142 s, RIFE 24 s, VSR 18 s, volle Studio-Kette `h3.ref2video_full.5` mit 243 Bildern 480 s (2560x1408, 48 fps, Ton). Unter Torch 2.11 (cu128: Speicherfehler beim Ref2VA mit 10 s; cu130: cuDNN-Fehler im LTX-Schritt) ging es nicht. Details: `docs/knowledge/modelltests.md`. `scripts/r2v_test.py` kennt `--audio-ref` und `--audio-secs`; die Audio-Referenz ist im Studio-Workflow noch nicht eingebaut (braucht Audio-Upload, `LoadAudio` ist Core).

## Audio-Referenz und Grenzen (2026-12-01)
Audio-Referenz im Studio: Workflows `h3.ref2video_hd_a.N` / `h3.ref2video_full_a.N` (N = 2 bis 9 Referenzbilder; `<Audio 1>` im Prompt), Upload ueber `POST /api/audio/upload?filename=...` (Ablage `<Datenordner>/_audio/`, `GET /api/audio`), Feld `audio` im Auftrag `/api/generate`, CLI `generate --audio DATEI`. Die Datei wird auf Clip-Laenge gekuerzt. Eine Oberflaeche zum Hochladen gibt es noch nicht (nur API/CLI).
Grenzen (siehe Eintrag in `modelltests.md`): 9 Referenzbilder gehen, 3 Referenzvideos gehen (nur Testskript), 9:16 geht, Laenge: 12 s (294 Bilder) laeuft, 13,7 s und 15 s mit Speicherfehler (Browser-Last beim Test).

## Video-Referenz (2026-12-01)
Im Studio: Workflows `h3.ref2video_hd_a.N` / `h3.ref2video_full_a.N` nehmen optional bis 3 Video-Referenzen (`<Video n>`, Manifest-Schluessel `video_refs`). Upload `POST /api/video/upload?filename=...` (Ablage `<Datenordner>/_video/`), Feld `videos` (+ `video_secs`, Standard 12, hoechstens 15) in `/api/generate`, CLI `generate --video DATEI [--video-secs 12]`. Aufbereitung beim Erzeugen mit ffmpeg (`ref_video.py`): 24 fps, gekuerzt (mindestens 2 s), auf die Pixelflaeche des Clips verkleinert, Ton bleibt (Soundtrack des Referenzvideos); Original bleibt unveraendert, Sidecar traegt `videos`. Test: Tanzvideo + Musik, 12 s, 851 s (siehe `modelltests.md`). Laenge: 15 s geht nur ohne LTX-Schritt (Ref2VA allein 202 s).

## Studio-Seite "Video" und Workflow ohne LTX (2026-12-01)
Neues Modul **Video** (`modules/video.py`, Seite `#/video-erzeugen`, `pages/VideoMaker.svelte`): Referenzbilder waehlen (bis 9, geteilte Auswahl mit "Erzeugen"), Audio und Video hochladen und auswaehlen, Prompt (Geruest-Knopf), Laenge 5 bis 15 s, Format Quer/Hoch 640x352, Ablauf **Basis** (`h3.ref2video_base_a.N`, nur Ref2VA + Ton, bis 15 s), **HD** (LTX, bis 12 s) oder **Voll** (HD + RIFE + VSR, bis 12 s). Audio ist bei allen `_a`-Workflows wahlfrei (`"audio": "optional"`: ohne Datei werden die Audio-Knoten entfernt). Ergebnis landet in der Galerie (Projekt `video`), Freigabe per Klick wie sonst. Die Seite teilt `form.refs` mit der Seite "Erzeugen".
