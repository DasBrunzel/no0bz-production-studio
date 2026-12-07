# LTX Ingredients im Studio (Referenzbogen → Clip)

Stand 2026-12-07, CachyOS. Experimentell. Seite **Video**, Abschnitt „Clip aus Referenzbogen“; Workflows `ltx.ingredients.2`, `.3`, `.4` (Engine `ltx`).

## Was es tut
Das Studio baut aus 2 bis 4 gewählten Bildern einen **Referenzbogen** (`src/no0bz_production_studio/ingredients_sheet.py`) und übergibt ihn als Standbild-Video an die LTX-2.3-IC-LoRA „Ingredients“ (distilled 1.1 int8, 8 Schritte, CFG 1, mit Ton). Ergebnis: ein Clip mit 2, 3 oder 4 Sekunden (49, 73, 97 Bilder bei 24 je Sekunde), 768×448 oder 448×768.

- Bogen im **Seitenverhältnis des Clips**: 1728×1008 (Querformat) bzw. 1008×1728 (Hochformat). 2 Bilder: nebeneinander bzw. übereinander, 3 und 4 Bilder: 2×2.
- Bilder werden ohne Verzerrung und ohne Beschnitt in ihr Feld eingepasst, Hintergrundfarbe aus der Ecke des ersten Bildes. Die Originale bleiben unverändert.
- Der gebaute Bogen wird mit dem Ergebnis aufbewahrt (`<Projekt>/<Datum>/_sheets/<Ergebnisname>.png`, erscheint nicht als eigenes Ergebnis in der Galerie). Das Protokoll (`.json`) nennt die Originale mit SHA-256 und `ingredients_sheet` (Anzahl, Ausrichtung, Größe).
- Prompt im Format der Modellkarte: `### Reference Sheet Description` (Anordnung der Felder + Variable `CHARACTER` = Beschreibung der Figur) und `### Target Description` (= Szene). Der Prompt wird nicht umgeschrieben (`force_raw_prompt`).
- Freigabe wie bei allen Ergebnissen nur per Klick; Inhaltsregeln wie bei jedem anderen Auftrag (Rollen und Herkunft der Referenzen werden geprüft).

## Empfehlungen aus den Tests
- **Gesichter groß zeigen:** zwei Nahaufnahmen (frontal, Dreiviertel) plus ein Oberkörper. Test mit großem Gesicht: Gesichtsähnlichkeit Median 0,59 bis 0,73, mit einem Ganzkörper-Bogen nur 0,22 bis 0,26 (`docs/knowledge/modelltests.md`).
- **Die Reihenfolge der Bilder bestimmt die Ansichten im Clip:** Bei vier Bildern (frontal, Dreiviertel, Seite, Rücken) zeigt der Clip diese Ansichten nacheinander (die Figur dreht sich). Für einen ruhigen Frontal-Clip nur Frontal-Bilder wählen.
- **Hintergrund des Bogens kann übernommen werden** (im Einzeltest einmal weißer Studiohintergrund). Ein Bogen mit passendem Hintergrund oder Szenenangabe im Prompt hilft.
- Das Gesicht wird nur gemessen, nicht automatisch geprüft: Freigabe bleibt beim Benutzer.

## Voraussetzungen (geprüft am 2026-12-07)
- Custom Node `ComfyUI-LTXVideo` (Lightricks, 1.1.1, Commit ced6bad) in `ComfyUI/custom_nodes/`, mit Freigabe installiert; zusätzliche Pakete in der ComfyUI-venv: `colour-science`, `diffusers`, `ninja`, `OpenImageIO` (Torch unverändert). Knoten: `LTXICLoRALoaderModelOnly`, `LTXAddVideoICLoRAGuide`.
- Datei `ltx-2.3-22b-ic-lora-ingredients-0.9.safetensors` (1308778338 Byte) in `models/loras/`. Bei Hugging Face gesperrt: Die Zustimmung (Weitergabe der Kontaktdaten an Lightricks) gibt nur der Benutzer; im Modellkatalog steht der Eintrag deshalb als `manual`. Hash lokal berechnet (515e4e13…9559), gegen Hugging Face nicht prüfbar.
- LTX-2.3-Modelle wie beim LTX-Upscaler (distilled int8, Gemma 3 fp8, Text-Projection, Video- und Audio-VAE).
- Lizenz: LTX-2 Community License (Text nicht gelesen), `commercial` im LoRA-Katalog unbekannt.

## Messwerte (8 GB, `--lowvram`)
| Lauf | Bilder | Laufzeit |
|---|---|---|
| 3 Bilder, 768×448 | 73 | 100 s (kalt) |
| 2 Bilder, 768×448 | 73 | 97 s |
| 4 Bilder, 448×768 | 73 | 159 s |
| 2 Bilder, 768×448, über die Oberfläche/API | 49 | 85 s |

Gesichtsähnlichkeit (InsightFace, über jedes 6. Bild, gegen die frontale Nahaufnahme): 3 Bilder Median 0,70 (alle Bilder 0,66–0,74); 2 Bilder bis zur Kopfdrehung 0,66, danach Rückansicht (Wert fällt); 4 Bilder 0,66 → 0,14 mit den Ansichten. Belege: `Bilder/Data/ltx_ingredients_studio_2026-12-07/`.

## Nicht gelöst / offen
- Nur 3 Seeds je Konfiguration; keine Läufe über 4 Sekunden (97 Bilder ungetestet).
- Bogen wird nicht automatisch aus Charakterkarten zusammengestellt; die Auswahl geschieht über die Referenzen der Seite Video.
- Keine Nachbearbeitung (RIFE, VSR) und kein Upscaler im Ablauf; `video.post_full.1` gilt für H3-Clips (Ergebnis mit LTX-Ton ungetestet).
- Windows nicht getestet.
