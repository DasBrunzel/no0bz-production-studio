# System Audit (CachyOS, 2026-11-29)
Maschinenlesbar: `system_audit.json`, `comfyui_inventory.json`, `model_inventory.json/.md`.

- OS: CachyOS, Kernel 7.3.6, x86_64; 16 Threads, 62 GiB RAM; RTX 3060 Ti (7,8 GB nutzbar), Treiber 620.73.04
- Python: 3.11.18 und 3.14.10 (System), Anaconda 3.13.9 (unveraendert)
- ComfyUI Bestand `~/ComfyUI_MiniMaxH3`: 0.35.0, torch 2.14.0+cu130, 60 Custom Nodes, auf MiniMax H3 zugeschnitten; **nicht gestartet, nicht veraendert**
- ComfyUI neu `~/no0bz-reference-studio-comfyui`: 0.46.0, Python 3.11.18, torch 2.11.0+cu128, 1097 Nodes, ComfyUI-GGUF
- Modelle: 430 GiB im Bestand, per `extra_model_paths.yaml` eingebunden (nichts kopiert)

## Integrationstests (echte Workflows, Referenzbilder einer Testfigur, nur lesend vom NAS geholt)
| Engine | Ergebnis | Zeit |
|---|---|---|
| FLUX.2 Klein 4B fp8, 1 Referenz, 768x1344, 4 Schritte | Identitaet gut (Glatze, Bart, Zopf, Tattoos, Stulpen, Brille); Kopf-Tattoo fehlte | 22 s |
| Qwen-Image-Edit-2511 Q5_K_M GGUF + Lightning-4-Step-LoRA, 2 Referenzen (Person + Bass) | Sehr gut: Kopf-/Arm-Tattoos, Bass aus Ref 2 korrekt | 68 s |

Beobachtung: Qwen uebernimmt die Ausgabegroesse von Referenz 1 (Latent aus Bild); fuer 16:9/9:16 muss ein leeres Latent in Zielgroesse verwendet werden (Phase 2).

## Entscheidung
**B**: Neue Installation mit gezielter Ergaenzung (ComfyUI-GGUF) ist verwendbar; Bestandsinstallation bleibt unveraendert. Text-Encoder-Passung ist durch beide Laeufe bestaetigt.

## Recherche und Messreihe Qwen-Image-Edit-2511 (2026-11-29)
Quellen: Civitai-/Hugging-Face-Listen (nur lesend), offizieller Workflow der fal Multiple-Angles-LoRA.
Geladen (freigegeben): `qwen-image-edit-2511-multiple-angles-lora.safetensors` (281 MB, Apache-2.0, Hugging Face `fal/Qwen-Image-Edit-2511-Multiple-Angles-LoRA`) in `ComfyUI/models/loras` der neuen Installation.
Nicht geladen: Civitai-Workflows (Swap Anything, Segment Inpaint, Multi-view Character); Civitai verlangt Anmeldung fuer Downloads.

| Variante | Aufbau | Ergebnis | Zeit |
|---|---|---|---|
| A | Basis (Shift 3.0) | Identitaet + Bass gut | 74 s |
| B | + FluxKontextMultiReferenceLatentMethod(index_timestep_zero), CFGNorm, Shift 3.1 (offizieller Workflow) | optisch gleichwertig zu A | 48 s |
| C | B + Winkel-LoRA, Prompt `<sks> right side view eye-level shot medium shot`, 1 Referenz | Profil sauber, Tattoos erhalten; **erfundener Zopf am Hinterkopf** (nicht in der Referenz) -> QC-Fall | 50 s |

Entscheidung: B wird Standard fuer Qwen (`workflows/qwen/multi_reference_official.json`). FLUX Klein 4B (destilliert) bleibt schnelle Entwurfs-Engine; Klein 9B nur mit Nicht-kommerzieller Lizenz, vorerst nicht verwendet.
