# LoRA-Inventar (Stand 2026-12-06, CachyOS)

Nur lesend erfasst mit `scripts/lora_inventory.py` (liest nur den Safetensors-Header, keine Gewichte, kein ComfyUI-Eingriff).
Neu erzeugen: `python3 scripts/lora_inventory.py [--dir <Ordner>]`. Spalte "Workflows" = feste Verdrahtung in `workflows/*.json`
(per `manifest.json`). Workflows mit Platzhalter `{{LORA}}` (`flux2.lora_t2i.0`, `flux2_9b.lora_t2i.0`, `krea2.lora_t2i.0`,
`qwen21.edit_lora.1/.2`) nehmen jede LoRA des passenden Basismodells; dort nutzbar sind u. a. Dever (Klein 9B), `gmsspritesheet1`,
Krea-Stile, `qwen-image-2.1-consistency/-outfit-swap`, `limbicnation_pixel_art_klein4b` (Klein 4B).

## 1. Studio-ComfyUI (`<install_dir>/models/loras`, 25 Dateien, ca. 7,6 GB)
| Datei | MB | Basis (Metadaten/Tensornamen) | Rang | Workflows |
|---|---|---|---|---|
| CIV_HighDetail__HighDetail.safetensors | 700 | Flux-Familie (aus Tensornamen) | 64 | flux2_9b.text_to_image, flux2_9b.multiref.1, flux2_9b.multiref.2 (+4) |
| CIV_Lillify__Lillify.safetensors | 87 | flux-community/FLUX.2-klein-base-9B | 16 | - |
| CIV_REAL_HDR__REAL_HDR.safetensors | 700 | Flux.2/lora | 64 | - |
| CIV_RealSkin__RealSkin.safetensors | 696 | Flux-Familie (aus Tensornamen) | 64 | flux2_9b.text_to_image, flux2_9b.multiref.1, flux2_9b.multiref.2 (+2) |
| CIV_V3_flux_klein_instapic__V3_flux_klein.safetensors | 166 | flux2_klein_9b | 32 | - |
| CIV_ultra_real_v5_pro__ultra_real_v5_pro.safetensors | 166 | Flux-Familie (aus Tensornamen) | 32 | - |
| Krea2Weight_v3.safetensors | 107 | Qwen/Krea (aus Tensornamen) | 16 | krea2.weight_slider.0, krea2.identity_slider.2 |
| PULPKHOR.safetensors | 83 | flux2_klein_9b | 16 | flux2_9b.style_pulpkhor.1 |
| bfs_body_swap_v1.0_qwen_2.1.safetensors | 210 | qwen_image_2 | 64 | qwen21.person_swap.2 |
| bfs_head_v1.1_qwen_2.1.safetensors | 260 | qwen_image_2 | 64 | - |
| dever_arcane_f2k_9b.safetensors | 83 | flux2_klein_9b | 16 | - |
| dever_cyanide_and_happiness_f2k_9b.safetensors | 83 | flux2_klein_9b | 16 | - |
| dever_devil_may_cry_f2k_9b.safetensors | 166 | flux2_klein_9b | 32 | - |
| gmsspritesheet1.safetensors | 166 | flux2_klein_9b | 32 | - |
| h3_image_character_swap_v1.safetensors | 155 | minimax_h3_image | 16 | h3image.charswap.2 |
| krea2_style_acid_horror_manga.safetensors | 235 | fal/krea-2 | 32 | - |
| krea2_style_aged_wetplate_monochrome.safetensors | 235 | fal/krea-2 | 32 | - |
| krea2_style_airy_anime_watercolor.safetensors | 235 | fal/krea-2 | 32 | krea2.youth_t2i.0 |
| limbicnation_pixel_art_klein4b.safetensors | 325 | unbekannt | 64 | - |
| minimax_h3_image_character_swap_multiple_by_color_fro_v0.1.safetensors | 75 | minimax_h3_image | 10 | - |
| minimax_h3_pdmd_2nfe_comfyui.safetensors | 1956 | MiniMaxAI/MiniMax-H3 transformer (MiniMaxH3Transformer3DMode | 128 | h3image.w4a8fast.5 |
| p_qwen_image_2.1_8step_v0.1-comfyui-T8.safetensors | 336 | Qwen/Krea (aus Tensornamen) | 64 | - |
| qwen-image-2.1-consistency.safetensors | 159 | qwen_image_2 | 32 | - |
| qwen-image-2.1-outfit-swap.safetensors | 159 | qwen_image_2 | 32 | - |
| qwen-image-edit-2511-multiple-angles-lora.safetensors | 295 | Qwen Image Edit (aus Tensornamen) | 16 | qwen.camera_angle |

Hinweise:
- "Rang" = LoRA-Rang (kleinere Dimension der A-Matrix); je hoeher, desto groesser die Datei.
- Basismodell stammt aus Metadaten (`ss_base_model_version`, `base_model`) oder, wo diese fehlen, aus den Tensornamen (nur Hinweis, nicht gesichert).
  Aus anderen Quellen (Katalog/Modelltests): `CIV_HighDetail`, `CIV_RealSkin` = Klein 9B; `limbicnation_pixel_art_klein4b` = Klein 4B;
  `CIV_REAL_HDR`, `CIV_ultra_real_v5_pro` = Flux.2 Klein (9B vermutet, ungetestet); `p_qwen_image_2.1_8step_v0.1` = Qwen Image 2.1 (Speed-LoRA, ungetestet).
- Ungenutzt und ungetestet: `CIV_Lillify`, `CIV_REAL_HDR`, `CIV_V3_flux_klein_instapic`, `CIV_ultra_real_v5_pro`, `bfs_head_v1.1`,
  `minimax_h3_image_character_swap_multiple_by_color…v0.1`, `p_qwen_image_2.1_8step`.
- Lizenzen: Civitai-LoRAs (`CIV_*`, `PULPKHOR`, `Krea2Weight`, Qwen-2.1-Consistency/Outfit-Swap) nur privat/nicht kommerziell; Qwen = Research-Lizenz;
  Klein 9B = FLUX Non-Commercial; H3 = MiniMax Community License (siehe `workflows/models_catalog.json`, Feld `license`).

## 2. Zusaetzlich sichtbar ueber `extra_model_paths.yaml` (alte Installation, nur lesend eingebunden)
Das Studio-ComfyUI bindet `loras` der alten H3-Installation ein. Die in Workflows genutzten Lightning-, Turbo- und Identity-Edit-LoRAs
liegen **dort**, nicht im Studio-Ordner (Lightning 4 Schritte, `minimax_h3/minimax_h3_ref2v_turbo_4step_v0.1…`, `krea2/krea2_identity_edit_v2`,
`minimax_h3/…ema_ckpt850…`). **Nachtrag 2026-12-06:** Die vier in Workflows genutzten LoRAs wurden mit Freigabe des Benutzers nach `<install_dir>/models/loras/` kopiert (Inhalt per `cmp` geprueft): `Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16`, `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16` (Wurzel), `minimax_h3/minimax_h3_turbo_4step_ema_ckpt850_pruned_comfyui`, `krea2/krea2_identity_edit_v2`. Die Alt-Installation blieb unveraendert und ist weiter ueber `extra_model_paths.yaml` eingebunden; die Studio-Kopie hat Vorrang. Damit laufen die Studio-Workflows auch ohne die alte Installation.
Teils doppelt vorhanden (Wurzel und `minimax_h3/`).

| Datei | MB | Basis (Metadaten/Tensornamen) | Rang | Workflows |
|---|---|---|---|---|
| ACE_Plus/comfyui_local_lora16.safetensors | 153 | Flux-Familie (aus Tensornamen) | 16 | - |
| ACE_Plus/comfyui_subject_lora16.safetensors | 153 | Flux-Familie (aus Tensornamen) | 16 | - |
| Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors | 850 | Qwen Image Edit (aus Tensornamen) | 64 | qwen.multiref.1, qwen.multiref.2, qwen.multiref.3 (+3) |
| krea2/BeMyHero_-_LilithX_epoch_9.safetensors | 229 | krea2 | 32 | - |
| krea2/Nelly_Fraser_Krea2_v1_000000500.safetensors | 229 | krea2 | 32 | - |
| krea2/Verite_realism.safetensors | 457 | krea2 | 64 | - |
| krea2/dr0selena_krea2_v2.safetensors | 229 | krea2 | 32 | - |
| krea2/faynt_krea2_v1.safetensors | 229 | krea2 | 32 | - |
| krea2/krea2_general_edit_v2.safetensors | 1828 | unbekannt | 256 | - |
| krea2/krea2_identity_edit_v2.safetensors | 1828 | unbekannt | 256 | krea2.identity_edit.2, krea2.identity_slider.2 |
| krea2/zclclementine_krea2_best.safetensors | 235 | Krea-2/lora | 32 | - |
| krea2_darkbrush.safetensors | 469 | unbekannt | 32 | - |
| ltx-2.3-22b-ic-lora-deblur-0.9.safetensors | 906 | Qwen/Krea (aus Tensornamen) | 128 | - |
| ltx-2.3-22b-ic-lora-in-outpainting-0.9.safetensors | 1309 | Qwen/Krea (aus Tensornamen) | 128 | - |
| ltx-2.3-22b-ic-lora-ingredients-0.9.safetensors | 1309 | Qwen/Krea (aus Tensornamen) | 128 | - |
| ltx-2.3-22b-ic-lora-motion-track-control-ref0.5.safetensors | 327 | Qwen/Krea (aus Tensornamen) | 32 | - |
| ltx-2.3-22b-ic-lora-union-control-ref0.5.safetensors | 654 | Qwen/Krea (aus Tensornamen) | 64 | - |
| ltx-2.5-22b-distilled-lora-450-bf16.safetensors | 8900 | unbekannt | 256 | - |
| minimax_h3/Nelly_Fraser_H3_v1_000001649.safetensors | 155 | minimax_h3 | 16 | - |
| minimax_h3/Nelly_Fraser_LTX25_v1_000001000.safetensors | 674 | ltx2 | 32 | - |
| minimax_h3/minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors | 1956 | Comfy-Org/MiniMax-H3 minimax_h3_fl2va_bf16.safetensors | 128 | - |
| minimax_h3/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors | 1956 | Comfy-Org/MiniMax-H3 minimax_h3_fl2va_bf16.safetensors | 128 | - |
| minimax_h3/minimax_h3_ref2v_lightx2v_turbo_4step_v0.1_resized_avg_rank_20_bf16.safetensors | 307 | unbekannt | 2 | - |
| minimax_h3/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors | 1956 | Comfy-Org/MiniMax-H3 minimax_h3_fl2va_bf16.safetensors | 128 | h3.ref2video.2, h3.ref2video.3, h3.ref2video.4 (+36) |
| minimax_h3/minimax_h3_taomate_3step_lora_avg_rank_19_bf16.safetensors | 182 | unbekannt | 12 | - |
| minimax_h3/minimax_h3_turbo_4step_ckpt500.safetensors | 780 | MiniMax-H3 | 16 | - |
| minimax_h3/minimax_h3_turbo_4step_ema_ckpt850_pruned_comfyui.safetensors | 620 | MiniMax-H3 | 64 | - |
| minimax_h3/zclclementine_minimax_h3_reflora.safetensors | 152 | MiniMax-H3/lora | 16 | - |
| minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors | 1956 | Comfy-Org/MiniMax-H3 minimax_h3_fl2va_bf16.safetensors | 128 | - |
| minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors | 1956 | Comfy-Org/MiniMax-H3 minimax_h3_fl2va_bf16.safetensors | 128 | - |
| minimax_h3_ref2v_lightx2v_turbo_4step_v0.1_resized_avg_rank_20_bf16.safetensors | 307 | unbekannt | 2 | - |
| minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors | 1956 | Comfy-Org/MiniMax-H3 minimax_h3_fl2va_bf16.safetensors | 128 | h3.ref2video.2, h3.ref2video.3, h3.ref2video.4 (+36) |
| minimax_h3_taomate_3step_lora_avg_rank_19_bf16.safetensors | 182 | unbekannt | 12 | - |
| minimax_h3_turbo_4step_ckpt500.safetensors | 780 | MiniMax-H3 | 16 | - |
| wan_i2v/construction_50_epochs.safetensors | 359 | unbekannt | 32 | - |
| wan_i2v/decay_50_epochs.safetensors | 359 | unbekannt | 32 | - |

Einordnung (aus Namen/Metadaten): Speed-LoRAs (Lightning, H3-Turbo, ACE_Plus), LTX-2.3-IC-LoRAs (deblur, in/outpainting, ingredients, motion-track, union-control) und
Distill-LoRA LTX 2.5 (8,9 GB), Wan-I2V-LoRAs (`construction`, `decay`). `krea2/*` ausser `*_edit_v2` und `krea2_darkbrush` sowie `Nelly_Fraser_*`
sind Personen-/Charakter-LoRAs (benannte Figuren): Einsatz nur nach `docs/CONTENT_POLICY.md`, im Studio nicht verdrahtet.

## 3. Befunde
- Keine Dateien wurden veraendert; Hashes nicht berechnet (nur Header gelesen).
- Die Studio-Verwaltung kennt LoRAs bisher nur ueber feste Workflow-Dateien und `models_catalog.json`; `cards.py` erkennt LoRAs grob am Modellnamen.
- Lizenzfeld im Katalog ist teils "pruefen" (Krea-Style, Fast-LoRA, Identity-Edit): in der Verwaltung als Pflichtfeld nachziehen.

## 4. Nachtrag 2026-12-10: LoRA-Paket des Benutzers (CachyOS)
Quelle: Download-Ordner des Benutzers (je Unterordner `infos.txt` mit Civitai-Links), **kopiert** (Originale bleiben) nach
`<install_dir>/models/loras/krea2/` (27 Dateien) und `.../minimax_h3/` (2 Dateien). Trigger, Stärken und Quellen aus der
öffentlichen Civitai-API; alle Einträge mit SHA-256 in `workflows/lora_catalog.json`, `commercial: false` (Studio-Regel).
- Krea 2 (Basis `krea2`, nutzbar in `krea2.lora_t2i.0`, `krea2_raw.text_to_image`, `krea2(.raw).identity_lora.2`):
  Stile Amionstyle, 2000er-Cartoon, Astoro (lag im H3-Ordner, Header sagt Krea 2), Amano, Ashen Requiem, JoeyRex, Sumi-Neon (Marathon am 2026-12-10 entfernt, siehe unten);
  Regler SchmusRealism (Streaks, Fluffiness, Flyaways, Shininess, Skin), Detail-Slider, Realistic-Slider; Realismus Human Diversity,
  Lenovo, NiceGirls, Realism Engine (LoKr), Realistic Snapshot (LoKr).
- Erwachsenen-LoRAs (`content: adult`, nur mit Haken NSFW, siehe `docs/CONTENT_POLICY.md`): AIO NSFW, BetterNudes, Mystic XXX,
  NSFW-Helper-Slider sowie nach dem Test die Stile Khyle, Linestyle (ungefragt nackt) und Snegovski (stark sexualisiert).
  **Am 2026-12-10 auf Wunsch des Benutzers entfernt** (Kopie im Studio-LoRA-Ordner gelöscht, Katalogeintrag entfernt, Original bleibt im
  Download-Ordner): Mystic XXX, BetterNudes (nud3) und Linestyle – im Erwachsenen-Test ohne Wirkung bzw. mit stark verfremdetem Gesicht.
  Ergebnisse weiter in `docs/knowledge/modelltests.md`.
- H3 Image (Basis `h3_image`, nutzbar in `h3image.text_to_image`): CineVivid, h3paint.
- Nicht übernommen: `krea2_general_edit_v2` (identisch mit vorhandener Datei, gleiche Prüfsumme);
  `Krea_2_Bartablo_Voltage_Anime_v0_1_fp8_scaled` (13,5 GB) ist **keine LoRA**, sondern ein komplettes Krea-2-Turbo-Modell (Fine-Tune); auf Wunsch des Benutzers als Bildmodell `krea2_anime` nach `diffusion_models/` kopiert (Modellkatalog).
- Testergebnisse: `docs/knowledge/modelltests.md` (Eintrag 2026-12-10 „LoRA-Paket“).
- Nachtest 2026-12-10 (3 Seeds × 0,7/1,0/1,4): Amano und JoeyRex deutlicher Stil; h3paint nur mit Trigger `h3paint_style` und nur bei Figuren; Marathon nur bei Sci-Fi-Motiven (schreibt „MARATHON“ ins Bild). Entscheidung des Benutzers (2026-12-10): Amano, JoeyRex und h3paint bleiben; **Marathon entfernt** (Kopie im Studio-LoRA-Ordner gelöscht, Katalogeintrag entfernt, Original bleibt im Download-Ordner).
