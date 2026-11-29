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

## Civitai-Workflows getestet (2026-11-29)
Heruntergeladen (Freigabe): `sam3.1_multiplex_fp16.safetensors` (1,67 GB, Hugging Face `Comfy-Org/sam3.1`, SAM-Lizenz) in `models/checkpoints` der neuen Installation. Civitai-Zips ueber die angemeldete Browsersitzung des Benutzers; Ablage der JSONs ausserhalb des Repos (`~/no0bz-reference-studio-comfyui/vorlagen_civitai/`, Lizenz unklar).
Die Originale (Segment Inpaint, Swap Anything, Multi-view) brauchen 14+ Custom-Node-Pakete bzw. ein NSFW-Checkpoint und wurden **nicht** unveraendert ausgefuehrt. Stattdessen nachgebaut mit nativen Nodes: `workflows/qwen/segment_swap.json`
(SAM3-Textsegmentierung -> Maske vergroessern/weichzeichnen -> Qwen-Edit mit Referenz -> nur der Maskenbereich wird ins Original zurueckkompositiert).
Test: FLUX-Buehnenbild, Segment "bass guitar", Referenz `BASS_kade`: Maske sehr genau (ein kleiner Fehlpunkt), Bass durch Referenzbass ersetzt, Rest pixelgleich zum Original, 62 s. Der Aufbau bildet den "Referenzschutz" ab (alles ausserhalb der Maske bleibt unveraendert) und eignet sich fuer die semi-automatische Korrektur in Phase 4.

## Tests mit dem Band-Projekt "Static Halo" (2026-11-29)
Referenzen vom NAS nur lesend und nicht im Repo. Wichtig: Bilder unter `_alt/` zeigen die **alten** Mitglieder; es gelten die Band-Bibel v0.5 und die Ordner unter `04_Charaktere` (neues Aussehen Jessy/Kade/Rei, Aleksi/Marcus unveraendert).

| Test | Engine | Ergebnis | Zeit |
|---|---|---|---|
| Szene aus 3 Referenzen (Person Kade + Bass + Location Dach/Skyline), **16:9** 1280x720, leeres Latent (`workflows/qwen/scene_3refs_format.json`) | Qwen 2511 | Sehr gut: Backsteinmauer und Skyline uebernommen, nur Kade im Bild (Prompt verbot andere Personen), Gesicht/Tattoos/Bass stimmen; Handschuhe erfunden | 70 s |
| gleiche Szene **9:16** 720x1280 | Qwen 2511 | Ausgabe erzeugt (Bild nicht gesichtet) | 54 s |
| Video-07-Referenz 1.1 "LOC-A Proberaum" (Originalprompt der Planung, 1536x864, `workflows/flux2/text_to_image.json`) | FLUX Klein 4B | Sehr gut: Pyramidenschaum, Couch+Kissen, Boxenturm mit CRT, Synth mit rotem LED, Teppich mit Gaffer-Tape; Graffiti-Schrift unleserlich (gewollt) | 18 s |
| Video-07-Requisit 3.1 "CRT-Fernseher" (1024x768) | FLUX Klein 4B | Gut: graues Gehaeuse, Antenne, Knoepfe; Bildschirm zeigt Gitter statt weissem Rauschen | 6 s |
| Video-07-Kostuem 4.2.1 "Kade Ganzkoerper drinnen" 768x1344 (Refs: KADE_portrait + KADE_ganzkoerper) | Qwen 2511 | Identitaet gut (Kopf-Tattoos, Zopfbart, Arme, Brille); Cargoshorts, weisse Socken, Wallet-Chain korrekt. **Abweichungen:** Shirt aermellos statt kurzaermelig, Stulpen blieben trotz Verbot, Schrift fehlerhaft ("BURO VANCE" statt BURNCIRCUIT) | 68 s |

Erkenntnisse: (1) Orte/Requisiten lassen sich lokal in Sekunden erzeugen; (2) Text auf Kleidung ist unzuverlaessig -> QC-Pruefpunkt, ggf. Logo als eigene Referenz; (3) Kleidungsdetails der Referenz "kleben" (Stulpen) -> Negativ-/Entfernen-Schritt oder Segment-Swap; (4) fuer die Planung sind 59 Referenzbilder vorgesehen, bisher per Gemini; das Studio kann sie lokal erzeugen.

Recherche Phase 4 (QC): Gesichtsvergleich ueber InsightFace/ArcFace-Embeddings (Cosine-Similarity, Schwelle ca. 0.45-0.60, auf eigenen Daten kalibrieren); vorhandene ComfyUI-Nodes (Face Similarity u. a.). Aehnliche Pipelines (Qwen-Edit fuer Szenenfolge + Wan 2.2): RunComfy "Create Coherent Scenes", ComfyUI-vidflows; Hinweis: gleiche Nomen/Stil-Tags ueber Szenen beibehalten.
