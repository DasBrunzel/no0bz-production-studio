# Video-LoRA-Kandidaten (Recherche, 2026-12-06)

**Nur Recherche.** Nichts geladen, getestet oder installiert; ComfyUI und Umgebungen unverändert. Stand der Quellen: 2026-12-06 (CachyOS).
Grundlage: Punkt „Video-LoRAs“ in `docs/IDEEN_SAMMLUNG.md`, Video-Einträge in `docs/knowledge/modelltests.md`, Katalog `workflows/models_catalog.json`.

## Wie geprüft wurde
- **Quellen:** Hugging-Face-API (lesend: Modellliste, Dateigrößen mit `blobs=true`, Lizenz-Feld, Modellkarten-README), Beispiel-Workflow-JSON von Lightricks (GitHub, nur gelesen), Civitai-Liste (öffentliche API, lesend), lokaler Quellcode von ComfyUI 0.46.0 (`comfy_extras/`, nur gelesen).
- **Dateigrößen:** aus der HF-API. Per HEAD (`Content-Length`) nachgeprüft nur dort, wo die Datei ohne Anmeldung erreichbar ist (Realism-People-LoRA: 131 229 656 Byte = API-Wert). Die LTX-Dateien von Lightricks sind **gesperrt (gated, „Agree and Access“)** und liefern ohne Anmeldung 401; dort gilt nur der API-Wert.
- **Lizenz:** das Lizenzfeld der Modellkarte; ob kommerzielle Nutzung erlaubt ist, wurde **nicht** geprüft (Lizenztexte nicht gelesen).
- **Was nicht geprüft ist:** kein Lauf, keine Qualität, keine VRAM-/RAM-Messung. „Machbarkeit“ ist eine Einschätzung aus den Modellkarten und unseren Messwerten.

## Ausgangslage im Studio
- Installiert (laut Katalog): H3 **Ref2VA** (`minimax_h3_ref2va_pruned_int8_convrot`, ca. 21 GB) mit Turbo-LoRA v0.1 (Standard seit 2026-12-02), LTX-2.3 **distilled 1.1 int8 convrot** (ca. 21,5 GB) mit Upscaler x2 1.1 für die Hochskalierung (HD 12 s läuft in 560 s).
- **Nicht installiert:** H3 **FL2VA** (Erst-/Letztbild-Variante), Wan 2.2, ComfyUI-LTXVideo (Custom Nodes).
- Bekannte Grenzen: H3-Ref2VA bricht bei langen Clips mit LTX/RIFE/VSR am RAM ab (ComfyUI-Prozess hält bis 62 GB; Basis bis 15 s, mit Nachbearbeitung 10–12 s); Punktraster-Problem ist seed-abhängig (mit LoRA v0.1 14 von 14 Seeds sauber).
- **Nodes:** ComfyUI 0.46.0 enthält die Kern-Knoten `LTXVAddGuide`, `LTXVCropGuides`, `GetICLoRAParameters`, `LTXAVTextEncoderLoader`. **Nicht enthalten** sind `LTXAddVideoICLoRAGuide` und `LTXICLoRALoaderModelOnly` (im Quellcode gesucht, nicht gefunden). Der Lightricks-Beispiel-Workflow für Ingredients nutzt genau diese beiden sowie `GemmaAPITextEncode`; sie kommen aus dem Custom-Node-Paket `ComfyUI-LTXVideo`. Ob sich der Ablauf mit Kern-Knoten nachbauen lässt, ist **ungeprüft**.

## Tabelle A – LTX-2.3-IC-LoRAs (Basis LTX-2.3-22B, Lizenz: LTX-2 Community License, gated)

| Kandidat (Link) | Datei / Größe | Nutzen fürs Studio | Nodes | 8 GB / 62 GB | Hinweis |
|---|---|---|---|---|---|
| [Ingredients 0.9](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-Ingredients) | `…ingredients-0.9.safetensors`, 1308,8 MB | **Referenzpaket → Video:** ein Referenzbogen (Figuren, Requisiten, Ort) als Standbild-Video, Prompt „Reference sheet: … / Generated video: …“; Figur, Kostüm, Requisit und Ort bleiben konsistent. Passt zu unseren Charakterbögen. | Custom Nodes nötig (`ComfyUI-LTXVideo`: `LTXAddVideoICLoRAGuide`, `LTXICLoRALoaderModelOnly`); Beispiel-Workflow „Single_Stage_Distilled“ vorhanden | Trainiert auf 768×448, 121 Bilder, 24 fps (Karte: andere Auflösungen/Längen außerhalb des Trainings). Basismodell läuft schon (distilled int8), HD-Lauf 1280×704 war ok → plausibel, **ungeprüft**. Empfohlene Werte der Karte (Stärke 1,4, 30 Schritte) gelten für das Dev-Modell, nicht für distilled. | Reale Personen auf dem Bogen: nur nach Inhaltsregeln (Foto realer Person: kein Erwachsenen-Inhalt). |
| [Deblur 0.9](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-Deblur) | `…deblur-0.9.safetensors`, 906,1 MB | **Clip-Nachbearbeitung:** unscharfe (defokussierte) Clips schärfen, Motiv und Bildaufbau bleiben. | wie oben | wie oben; Referenz in Ausgabeauflösung (Faktor 1) | Nur Defokus-Unschärfe, keine Bewegungsunschärfe (laut Karte). |
| [Colorization 0.9](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-Colorization) | `…colorization-0.9.safetensors`, 906,1 MB | Schwarzweiß-Clips einfärben; für das Studio nur Randnutzen. | wie oben | wie oben | – |
| [Relight 1.0](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-Relight) | `…relight-1.0.safetensors`, 327,3 MB | Licht eines Clips ändern (Beispiel-Workflow „SingleStage_Distilled“ liegt bei). | wie oben | wie oben | – |
| [Clean-Plate 1.0](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-Clean-Plate) | 327,3 MB | Objekte/Personen aus Clip entfernen (Hintergrundplatte). | wie oben | wie oben | – |
| [In-/Outpainting 0.9](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-In-Outpainting) | 1308,8 MB | Clip erweitern/Bereiche ersetzen, z. B. 16:9 → 9:16. | wie oben | wie oben | – |
| [Union-Control](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-Union-Control) (nicht gated), [Motion-Track-Control](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-Motion-Track-Control) (nicht gated) | 654,5 MB / 327,3 MB | Steuerung über Pose/Tiefe/Kanten bzw. Bewegungsspuren. | wie oben | wie oben | Karten nicht gelesen. |
| [Pixel-Spatial-Upscaler x2/x4](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-Pixel-Spatial-Upscaler) | je 654,5 MB | Alternative zum vorhandenen Upscaler x2. | wie oben | wie oben | Bringt gegenüber dem vorhandenen Upscaler wohl wenig. |
| [DubIt](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-DubIt), [Decompression](https://huggingface.co/Lightricks/LTX-2.3-22b-IC-LoRA-Decompression) | 2466,7 MB / 906,1 MB | Synchronisation/Kompressionsartefakte. | wie oben | wie oben | DubIt mit 2,5 GB der größte; nicht weiter geprüft. |
| [LiconStudio MSR V2](https://huggingface.co/LiconStudio/LTX-2.3-Multiple-Subject-Reference) (Apache-2.0, nicht gated) | 654,4 MB | Mehrere Figuren als Referenz (ähnlich Ingredients, Fremdautor). | Beispiel-Workflow liegt bei; Nodes ungeprüft | wie oben | Fremdautor, Qualität unbekannt; Alternative zu Ingredients. |

**Nebenbefund:** Auf Hugging Face gibt es bereits `Lightricks/LTX-2.5-22b-IC-LoRA-*` (Ingredients, Colorization, Deblur u. a.). Ob sie mit unserem LTX-2.3-Modell laufen, ist **nicht geprüft** (vermutlich nicht; Basis ist 2.5) – nur als Hinweis. Die Dateien `ltx-2.3-22b-distilled-lora-384-1.1` (7,6 GB) und Kijai-Varianten sind Basis-/Distill-Dateien, keine IC-LoRAs.

## Tabelle B – MiniMax-H3-Video-LoRAs (Basis MiniMax-H3, Lizenz meist „MiniMax-H3 Community License“, Text nicht geprüft)

| Kandidat (Link) | Datei / Größe | Variante | Nutzen fürs Studio | Nodes | 8 GB / 62 GB | Hinweis |
|---|---|---|---|---|---|---|
| [lightx2v/Minimax-h3-Turbo](https://huggingface.co/lightx2v/Minimax-h3-Turbo): `ref2v_turbo_8step_v1.1_768p_comfyui_bf16` (und 4step v1.0) | 1956,2 MB (4 Schritte v1.0: gleich) | **Ref2VA** | **Beschleunigung/Qualität:** Nachfolger unseres Turbo v0.1 (gleiche Reihe, gleiche Größe wie die installierte Datei). Kann Punktraster und Schärfe verbessern (nur Vermutung). Katalog-Datei v0.1 ist dieselbe Reihe. | **Nativ** (wie bisher: nur LoRA tauschen) | Gleiche Größe wie v0.1; 8 statt 4 Schritte = etwa doppelte Sampler-Zeit; RAM-Verhalten unverändert (Engpass sind die Bildstapel in LTX/VSR, nicht die LoRA) | Auf der Seite stehen auch v1.0 (4 Schritte, 768p), `fl2v`-Varianten (brauchen FL2VA-Basis) und eine 34-GB-fp8-Datei (nicht nötig). |
| [alibaba-pai/MiniMax-H3-Acc-LoRAs](https://huggingface.co/alibaba-pai/MiniMax-H3-Acc-LoRAs) Ref2VA-Acc-8Step | 1372,5 MB | Ref2VA | Alternative Beschleunigung (offiziell von Alibaba-PAI, 8 Schritte). | nativ (ungeprüft: Komfy-Variante?) | wie oben | Karte nennt Vergleich zu lightx2v; Format für ComfyUI nicht geprüft. |
| [Ashmotv/H3-Style-Transfer-LoRA](https://huggingface.co/Ashmotv/H3-Style-Transfer-LoRA) `Style_transfer_DS_step1080` | 155,1 MB (v1.1: 38,8 MB) | **Ref2VA** | **Stil übertragen:** Stilreferenz (Bild oder Video) + einfacher Inhalts-Prompt; Trigger `Styl3_transf3r`. Passt zu Stil-Referenzen im Referenzpaket. | vermutlich nativ (nur Ref2VA-Knoten; Workflow nicht gelesen) | klein; gleiche Basis wie vorhanden → plausibel, ungeprüft | Lizenz „MiniMax Community“; Stand der Karte 2026-12-05 (sehr neu, viele experimentelle Dateien). |
| [fal/MiniMax-H3-Realism-People-LoRA](https://huggingface.co/fal/MiniMax-H3-Realism-People-LoRA) | 131,2 MB (HEAD bestätigt) | T2V/I2V/R2V | Realistischere Gesichter, Haut, Gestik. Trigger `r34l1sm`. | nativ (normale LoRA, „Load LoRA“ zwischen Modell und Sampler laut Karte) | klein | **Inhaltsregeln:** nur mit erfundenen Figuren und passender Karte; realistischer Look gilt nicht als Freibrief; nie Erwachsenen-Inhalt mit realen Personen. Unser Standard-Ref2VA bleibt auf Kartenwerten. |
| [akatz-ai/MiniMax-H3-Character-Swap-LoRA](https://huggingface.co/akatz-ai/MiniMax-H3-Character-Swap-LoRA) V1.5 | 155,1 MB | Ref2VA | Person in einem Quellclip durch eine Figur aus einem Referenzbild ersetzen. | Beispiel-Workflows nutzen **H3 Relay 2.0** (Custom Nodes, SAM-Masken) | klein, aber Relay-Ablauf arbeitet abschnittsweise mit Videostapeln → RAM-Grenze beachten (ungeprüft) | **Inhaltsregeln:** Ziel nur erfundene Figuren; Quellclip mit realer Person ist Foto/Video einer realen Person (Regel 3: kein Erwachsenen-Inhalt, kein Entkleiden). Bildvariante (`h3_image_character_swap_v1`) ist schon im Katalog. |
| [pablodawson/MiniMax-H3-360-Orbit-LoRA](https://huggingface.co/pablodawson/MiniMax-H3-360-Orbit-LoRA) | 155,1 MB | **FL2VA** (Erst-/Letztbild) | 360°-Kameraorbit um eine Figur aus einem Foto, schließt auf dem Startbild (verkettbar) → Charakter von allen Seiten. | nativ, **aber FL2VA-Basismodell nötig** (z. B. `fl2va_pruned_int8_convrot` 20,97 GB, nicht installiert) | zusätzliche ca. 21 GB; Nutzbarkeit auf 8 GB wie Ref2VA plausibel (gleiche Größe), ungeprüft | Hoher Aufwand wegen zweiter Basis; Nutzen für Referenzpaket (Turnaround-Video). |
| [Cseti/MiniMax-H3_Ref2VA-LoRA-CrossView-Warp_v1](https://huggingface.co/Cseti/MiniMax-H3_Ref2VA-LoRA-CrossView-Warp_v1) | 596,5 MB | Ref2VA | Gleiche Szene aus neuem Blickwinkel (Kameraversatz). | Custom Node `ComfyUI-CrossViewWarp` + MoGe | mittel; ungeprüft | Mehrere Zusatzpakete, neues Modell (MoGe). |
| [Jojocodex/minimax-h3-Camera-Motion-lora](https://huggingface.co/Jojocodex/minimax-h3-Camera-Motion-lora) (Apache-2.0) | 155,1 MB | unklar (Karte nicht gelesen) | Kamerabewegung steuern. | nativ vermutet | klein | Variante und Wirkung ungeprüft. |
| [akatz-ai/MiniMax-H3-Person-Remover-LoRA](https://huggingface.co/akatz-ai/MiniMax-H3-Person-Remover-LoRA) | 155,1 MB | Ref2VA (Relay) | Person aus Clip entfernen. | H3 Relay 2.0 | klein | Randnutzen. |

Nicht weiter betrachtet: die LoRA-Sammlung `Hearmeman/minimax-h3-loras` (Erwachsenen-Inhalt, passt nicht zu den Regeln für unsere Standardabläufe), die `taobao-content-ai/…PTD-RefAsymOPD`-Dateien (8,3 und 11,1 GB, keine LoRAs im üblichen Sinn), `lightx2v/…fp8` (34 GB).

## Tabelle C – Wan 2.2 (Basis Wan2.2-A14B, Lizenz Apache-2.0 laut Modellkarte)

| Kandidat (Link) | Datei / Größe | Nutzen | Nodes | 8 GB / 62 GB | Hinweis |
|---|---|---|---|---|---|
| [lightx2v/Wan2.2-Distill-Loras](https://huggingface.co/lightx2v/Wan2.2-Distill-Loras) | I2V: High-Noise 634,6 MB + Low-Noise 739,5 MB; T2V (1217): je 613,5 MB | 4-Schritt-Beschleunigung für Wan-2.2-A14B (je ein LoRA für High- und Low-Noise-Modell) | nativ (Standard-Wan-Workflow in ComfyUI) | LoRA klein, aber die **Basis fehlt**: je Modell fp8 14,3 GB (High + Low = 28,6 GB) plus Text-Encoder `umt5_xxl` fp8 6,7 GB (Comfy-Org-Repackaged; Datei `…_fp8_scaled`). Gesamt ca. 35 GB zusätzliche Downloads. 8 GB mit Offloading wahrscheinlich möglich (zwei A14B-Modelle nacheinander), ungeprüft. | Wan 2.2 Standard-Lightning auch in `lightx2v/Wan2.2-Lightning` (je 1227 MB); 5B-Variante (TI2V 10 GB) ist kleiner, für diese Distill-LoRAs nicht ausgelegt. |
| Civitai-Wan-2.2-LoRAs (Beispiele aus der Liste der meistgeladenen: „Instagirl WAN 2.2“, „Glass Kiss“ …) | je Eintrag unterschiedlich | Stil-/Effekt-LoRAs | nativ | – | Die öffentliche Liste (nach Downloads) enthält überwiegend Personen-/Erwachsenen-/Effekt-LoRAs ohne Bezug zu Charakterkonsistenz; **keine einzelne Datei bewertet**. |

Wan 2.2 hat für das Studio **keinen erkennbaren Mehrwert** gegenüber H3 Ref2VA (Referenzen) und LTX (Nachbearbeitung): Referenz-Konsistenz gibt es bei Wan nur mit Zusatzmodellen (VACE/Fun, nicht geprüft), die Basis ist ein dritter Satz von ca. 35 GB.

## Empfehlung: höchstens drei Kandidaten für einen späteren Test

| # | Kandidat | Größe zu laden | Aufwand | Warum |
|---|---|---|---|---|
| 1 | **H3 Ref2VA Turbo v1.1 (8 Schritte, 768p, ComfyUI-bf16)** von `lightx2v/Minimax-h3-Turbo` | 1956,2 MB | **klein:** eine Datei, nur LoRA im Workflow tauschen, kein Custom Node; Vergleich gegen v0.1 mit `scripts/dotscore.py` (Seeds 11–13 u. a.) | Trifft direkt das bekannte Problem (Punktraster, Qualität) und bleibt im vorhandenen Ablauf. Kosten: etwa doppelte Sampler-Zeit durch 8 Schritte (ungeprüft). |
| 2 | **LTX-2.3 IC-LoRA Ingredients 0.9** | 1308,8 MB (+ Custom Node `ComfyUI-LTXVideo`, Größe nicht ermittelt) | **mittel bis hoch:** Anmeldung/Zustimmung bei Hugging Face nötig (gated), Freigabe für Custom Node, neuer Workflow mit Referenzbogen als Standbild-Video, Prompt-Format `Reference sheet:` / `Generated video:` | Einziger Kandidat, der unser Referenzpaket (Charakterbogen) direkt in einen Clip übersetzt. Basis läuft bereits. Offen: Wirkung mit der distilled-Variante. |
| 3 | **H3 Style Transfer LoRA** (`Style_transfer_DS_step1080`) | 155,1 MB | **klein:** eine Datei, Workflow wie Ref2VA mit Stilreferenz | Günstig, gleiche Basis; testet, ob Stil-Referenzen im Videopaket funktionieren. Reserve: Deblur 0.9 (906,1 MB), falls später Clip-Nachbearbeitung gewünscht ist (gleicher Custom-Node-Aufwand wie Ingredients, daher zusammen testen). |

Nicht empfohlen im ersten Schritt: Orbit (zweite 21-GB-Basis FL2VA), Character Swap (Relay-Nodes, Inhaltsregeln), Wan 2.2 (ca. 35 GB neue Basis ohne Mehrwert), CrossView-Warp (viele Zusatzpakete).

## Offene Punkte / zu klären vor einem Test
- Lizenztexte (LTX-2 Community, MiniMax-H3 Community) lesen; Ergebnis in den LoRA-Katalog (`commercial`) eintragen.
- Hugging-Face-Zustimmung für die gesperrten LTX-Dateien (Weitergabe von Kontaktdaten laut Karte): **Entscheidung des Benutzers**.
- Custom Node `ComfyUI-LTXVideo` installieren (Freigabe nötig, Pakete in `venv-cu130-t214` prüfen) oder Nachbau mit Kern-Knoten versuchen.
- Neue Dateien nach Test mit Hash in `workflows/lora_catalog.json` aufnehmen; jeder Test in `docs/knowledge/modelltests.md`.
- Downloads nur nach Freigabe des Benutzers.

## Teststand (2026-12-06)
- **H3 Turbo v1.1 (8 Schritte):** getestet, kein Gewinn (1,75-fache Zeit, ca. 30 % weniger Bewegung, Punktraster mit dem verkleinerten Testaufbau nicht unterscheidbar). v0.1 bleibt Standard. Details: `docs/knowledge/modelltests.md`.
- **H3 Style Transfer (DS-1080):** getestet. Mit Anime-Referenz kaum Unterschied zur reinen Bildreferenz, **mit stark abweichendem Stil (Aquarell) wirkt die LoRA eindeutig** (ohne LoRA bleibt der Clip fotorealistisch). Konfiguration Style-LoRA 1,0 + Turbo v0.1, 8 Schritte (89 s) reicht; Merkmale der Referenzfigur (graue Haare) lecken in den Inhalt. Kandidat für einen festen Workflow.
- **LTX Ingredients:** getestet und als Studio-Workflow vorhanden (`docs/LTX_INGREDIENTS.md`).
- **LTX Deblur 0.9 (2026-12-09):** getestet, brauchbar (Schärfe ca. 5 → 15 bei Original 39, Motiv bleibt, Details erfunden, 69 s für 73 Bilder, 7,6 GB VRAM); als Studio-Workflow `ltx.deblur.1` eingebaut. Details: `docs/knowledge/modelltests.md`.

**Stand 2026-12-09:** H3 Style Transfer ist als Studio-Workflow `h3.style_transfer.1` umgesetzt (Seite Video, Abschnitt „Stil-Clip“), siehe `docs/knowledge/modelltests.md`.
