# LoRA-Kandidaten (Recherche 2026-12-06)

**Nur recherchiert. Nichts heruntergeladen, installiert oder getestet.** Angaben stammen aus Websuche-Treffern/Modellseiten und sind
vor einem Download auf der Modellseite zu pruefen (Lizenz, Basismodell, Dateigroesse). Groessen: "?" = nicht ermittelt.
Bereits vorhanden/getestet siehe `docs/LORA_INVENTAR.md` und `docs/knowledge/modelltests.md`.

| # | Kandidat | Basis | Zweck | Lizenz (Stand Recherche) | Groesse | Einordnung |
|---|---|---|---|---|---|---|
| 1 | [thedeoxen/refcontrol-FLUX.2-klein-9B-reference-pose-lora](https://huggingface.co/thedeoxen/refcontrol-FLUX.2-klein-9B-reference-pose-lora) | Klein 9B (laut Autor auch distilled, etwas schlechter) | Pose aus Pose-Map, Identitaet/Stil aus Referenz | LoRA-Lizenz nicht ermittelt; Basis FLUX Non-Commercial | ? | Passt zu Notiz 6.2; braucht Pose-Map (Vorverarbeitung) |
| 2 | [thedeoxen/…reference-depth-lora](https://huggingface.co/thedeoxen/refcontrol-FLUX.2-klein-9B-reference-depth-lora), […canny](https://huggingface.co/thedeoxen/refcontrol-FLUX.2-klein-9B-reference-canny-lora) | Klein 9B | Struktur-Steuerung per Tiefe/Kanten, mit ComfyUI-Workflow | nicht ermittelt | ? | Ort-/Kompositionstreue; Vorverarbeitung noetig |
| 3 | [nomadoor/flux-2-klein-9B-schematic-lora](https://huggingface.co/nomadoor/flux-2-klein-9B-schematic-lora) | Klein 9B **base** | 6 Aufgaben (relative Tiefe, Koerperpose, Ganzpose …) | flux-non-commercial v2.1 | ? | Fuer base-Modell gedacht; wir nutzen distilled 9B Q8: Kompatibilitaet unklar |
| 4 | [Leon1000/Flux.2-Klein-9B-MatchingPose](https://huggingface.co/Leon1000/Flux.2-Klein-9B-MatchingPose) (+ [Mannequin](https://huggingface.co/Djoyne/Flux.2-Klein-9B-Mannequin)) | Klein 9B | Pose-Transfer ueber Mannequin-Zwischenstufe (2 Stufen) | nicht ermittelt | ? | Aufwendig (zwei LoRAs/Stufen); erst nach 1 |
| 5 | [dx8152/Flux2-Klein-9B-Consistency](https://huggingface.co/dx8152/Flux2-Klein-9B-Consistency) | Klein 9B | Konsistenz bei Edit (Pendant zur Qwen-2.1-Consistency-LoRA) | nicht ermittelt | ? | Gut zu pruefen gegen Qwen-2.1-Consistency (Gesichtsmetrik) |
| 6 | [mario-d-robot/QIE-2511-MP-AnyLight](https://huggingface.co/mario-d-robot/QIE-2511-MP-AnyLight) | Qwen Image Edit 2511 | Licht aus Bild 2 auf Bild 1 uebertragen (Staerke 1) | nicht ermittelt; Qwen-Basis Apache-2.0 | ? | Deckt Licht-Referenz (Projektziel: Licht als Referenz); Qwen-2511-Workflow vorhanden |
| 7 | [mario-d-robot/QIE-2511-Studio-DeLight](https://huggingface.co/mario-d-robot/QIE-2511-Studio-DeLight) | Qwen Image Edit 2511 | neutrales Studiolicht | nicht ermittelt | ? | Optional; 2511 hat laut Qwen eine Licht-LoRA bereits eingebaut |
| 8 | [oumoumad/LumiPic](https://huggingface.co/oumoumad/LumiPic) | Qwen Image Edit 2511 | Relight (LogC3/LogC4-Varianten) | nicht ermittelt | ? | Nachrangig |
| 9 | LTX-2.3-IC-LoRAs (Ingredients, Deblur, Colorization) | LTX 2.3 | Video-Referenz/Restaurierung | **bereits vorhanden** (deblur, ingredients, in/outpainting, union-control in alter Installation) | siehe Inventar | Kein Download; nur testen |
| 10 | Wan 2.2 I2V/T2V Distill-LoRAs | Wan 2.2 | schnelle Videos | nicht recherchiert | ? | Notiz 3; erst wenn Wan als Engine gewuenscht (zweite Videoengine neben H3/LTX) |

Nicht weiterverfolgt: 2509-LoRAs von dx8152 (Relight, Light restoration, Multi-Angle-Lighting) – Basis Qwen 2509, nicht 2511, Kompatibilitaet nicht belegt.

## Regeln fuer alle Kandidaten
- Klein 9B und Civitai: nur privat/nicht kommerziell; unbekannte Lizenz = nicht kommerziell behandeln.
- Personen-/Likeness-LoRAs und "Realism People"/"Character Swap" nur nach `docs/CONTENT_POLICY.md`.
- Test je Kandidat: mit/ohne LoRA, 2 Seeds, Gesichtsmetrik, Eintrag in `docs/knowledge/modelltests.md` sofort nach dem Test.

## Entscheidung des Benutzers (offen)
1. Welche Kandidaten (Vorschlag Reihenfolge: **5, 1, 6**) sollen geladen werden? Je Download Dateigroesse/Lizenz vorher auf der Modellseite pruefen und hier eintragen.
2. Integrationsvorschlag (`docs/LORA_INTEGRATION.md`): Reihenfolge 1–5 freigeben? ComfyUI-Lora-Manager nicht installieren (Empfehlung) – einverstanden?
3. Fehlende Studio-LoRAs (Lightning, Turbo, Identity-Edit liegen nur in der alten Installation): ins Studio-ComfyUI kopieren (freigabepflichtig) oder alte Anbindung belassen?

## Pruefung der gewaehlten Kandidaten 5, 1, 6 (2026-12-06, Hugging-Face-API, nichts geladen)
Der Benutzer waehlte 5, 1, 6. Metadaten laut Modellkarte (Lizenzfeld; Volltext der Karte vor dem Test lesen). Alle oeffentlich, nicht gesperrt.

| # | Datei | Groesse | Lizenz (Feld) | Basis laut Karte | Ziel in `loras/` |
|---|---|---|---|---|---|
| 5 | `Flux2-Klein-9B-consistency-V2.safetensors` (+ `Klein-consistency.safetensors`, V1, gleiche Groesse) | 331 MB | Apache-2.0 | FLUX.2-klein-9B | `dx8152_flux2_klein9b_consistency_v2.safetensors` (nur V2) |
| 1 | `refcontrol_v2_poses.safetensors` | 166 MB | Apache-2.0 | FLUX.2-klein-**base**-9B (Autor: distilled ginge, etwas schlechter) | `refcontrol_klein9b_pose_v2.safetensors` |
| 6 | `QIE-2511-AnyLight_.safetensors` | 295 MB | Apache-2.0 | Qwen-Image-Edit-2511 | `qie2511_anylight.safetensors` |

Gesamt ca. 792 MB. Hinweis: Apache-2.0 der LoRA hebt die Basismodell-Lizenz nicht auf (Klein 9B bleibt nicht kommerziell). Beilagen-Workflows (`.json`) werden nur gelesen, nicht eingebunden.

## Ergebnis Download und Test (2026-12-06)
Mit Freigabe des Benutzers geladen (Groessen stimmen: 331.379.608 / 165.704.416 / 295.146.232 Byte) nach `<install_dir>/models/loras/` als `dx8152_flux2_klein9b_consistency_v2`, `refcontrol_klein9b_pose_v2`, `qie2511_anylight`.
- **5 Konsistenz V2:** getestet, kein messbarer Gewinn beim Szenenwechsel (Gesicht 0,49 ohne gegen 0,47 mit LoRA). Details: `docs/knowledge/modelltests.md`.
- **1 Pose:** nicht getestet, braucht Pose-Map und Klein-Base.
- **6 AnyLight:** nicht getestet, braucht Material-Preview-Bild und Blender-Rendering.
