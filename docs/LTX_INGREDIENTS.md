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
- **Ort und Licht immer in die Szene schreiben:** Ohne Ortsangabe wurde in allen 3 Testläufen der weiße Studiohintergrund des Bogens übernommen (Randhelligkeit 188–209); mit Ortsangabe („in a dim rehearsal room“, Lichtangabe) 39–53, der Raum wurde gebildet.
- **Mehrere Seeds:** Gesichtsähnlichkeit streut je Seed (Median 0,44–0,71); 3 bis 5 Seeds erzeugen und den besten wählen.
- Das Gesicht wird nur gemessen, nicht automatisch geprüft: Freigabe bleibt beim Benutzer.

## Voraussetzungen (geprüft am 2026-12-07)
- Custom Node `ComfyUI-LTXVideo` (Lightricks, 1.1.1, Commit ced6bad) in `ComfyUI/custom_nodes/`, mit Freigabe installiert; zusätzliche Pakete in der ComfyUI-venv: `colour-science`, `diffusers`, `ninja`, `OpenImageIO` (Torch unverändert). Knoten: `LTXICLoRALoaderModelOnly`, `LTXAddVideoICLoRAGuide`.
- Datei `ltx-2.3-22b-ic-lora-ingredients-0.9.safetensors` (1308778338 Byte) in `models/loras/`. Bei Hugging Face gesperrt: Die Zustimmung (Weitergabe der Kontaktdaten an Lightricks) gibt nur der Benutzer; im Modellkatalog steht der Eintrag deshalb als `manual`. Hash lokal berechnet (515e4e13…9559), gegen Hugging Face nicht prüfbar.
- LTX-2.3-Modelle wie beim LTX-Upscaler (distilled int8, Gemma 3 fp8, Text-Projection, Video- und Audio-VAE).
- Lizenz: LTX-2 Community License (Text nicht gelesen), `commercial` im LoRA-Katalog unbekannt.

## Bilder aus einer Charakterkarte vorschlagen
Auf der Seite Video: Karte wählen, „Bilder aus Karte vorschlagen“. Das Studio nimmt das **freigegebene** Referenzpaket der Karte (Charakter-Editor: Close-ups und Charakterbogen müssen freigegeben sein) und bildet die Liste: Nahaufnahme frontal, Nahaufnahme Dreiviertel, Oberkörper vorn (Zuschnitt aus dem Charakterbogen, `ingredients_sheet.suggest_parts/suggest_export`, API `POST /api/character/ingredients-suggest`). Die Zuschnitte werden als neue Dateien in einem neuen Ordner `Export_Ingredients[_n]` im Kartenordner abgelegt (Originale unverändert, nichts überschrieben, `card.json` mit Alter und Herkunft wird mitkopiert, damit die Inhaltsregeln greifen) und ersetzen die Referenzliste der Seite; der Benutzer kann sie danach ändern. Keine automatische Freigabe; Inhaltsregeln wie bei `/api/generate` (Kinder-/Jugend-Karten nur mit Herkunft „erfundene Figur“). Grenzen: Die Zuschnitte gehen vom Standard-Charakterbogen des Editors aus (vier Ansichten nebeneinander, Oberkörper = erstes Viertel, oberste 71,6 % der Höhe); Karten ohne Editor-Paket (Hand hochgeladene Bilder) bekommen keinen Vorschlag, sondern die Meldung, Bilder von Hand zu wählen. Jeder Klick legt einen weiteren Ordner an.

## Messwerte (8 GB, `--lowvram`)
| Lauf | Bilder | Laufzeit |
|---|---|---|
| 3 Bilder, 768×448 | 73 | 100 s (kalt) |
| 2 Bilder, 768×448 | 73 | 97 s |
| 4 Bilder, 448×768 | 73 | 159 s |
| 2 Bilder, 768×448, über die Oberfläche/API | 49 | 85 s |

### Seed-Test (5 Seeds, 2026-12-07)
| Konfiguration | Median der Seeds | Spanne | Laufzeit |
|---|---|---|---|
| Querformat, 3 Bilder (L3) | 0,61 | 0,51–0,71 | 99–103 s (ein Ausreißer 155 s) |
| Querformat, 2 Bilder (L2) | 0,66 | 0,44–0,67 | 98–101 s |
| Hochformat, 3 Bilder (P3) | 0,58 | 0,57–0,66 | 97–119 s (ein Ausreißer 149 s) |
| Hochformat, 4 Bilder (P4) | 0,61 | 0,59–0,68 | 97–101 s |
| Querformat, 3 Bilder, **97 Bilder (4 s)** | 0,68 (1 Seed) | – | 122,5 s |
| Querformat, 3 Bilder, ohne Ort im Prompt | 0,53–0,70 (3 Seeds) | – | 97 s, Hintergrund vom Bogen übernommen |

RAM: `ramwatch.sh` hat bei den 24 Läufen einschließlich 97 Bildern nie ausgelöst (Grenze 2500 MB frei); eine Grenze nach oben wurde nicht erreicht. Details: `docs/knowledge/modelltests.md`, Belege `Bilder/Data/ltx_ingredients_seeds_2026-12-07/`.

### Erste Tests (3 Seeds)
Gesichtsähnlichkeit (InsightFace, über jedes 6. Bild, gegen die frontale Nahaufnahme): 3 Bilder Median 0,70 (alle Bilder 0,66–0,74); 2 Bilder bis zur Kopfdrehung 0,66, danach Rückansicht (Wert fällt); 4 Bilder 0,66 → 0,14 mit den Ansichten. Belege: `Bilder/Data/ltx_ingredients_studio_2026-12-07/`.

## Nachbearbeitung
`video.post_full.1` (RIFE x2 + NVIDIA VSR x2) funktioniert mit einem Ingredients-Clip: 768×448 / 24 Bilder/s → 1536×896 / 48 Bilder/s, LTX-Ton bleibt erhalten, 10 s Laufzeit (Modelle warm; kalt etwa 1 Minute), mindestens 17 GB RAM frei. Der Clip erscheint in der Clip-Liste der Seite Video („Clip nachbearbeiten“). Gesichtstreue nach dem Hochskalieren nicht gemessen. Beleg: `docs/knowledge/modelltests.md`.

## Nicht gelöst / offen
- Gesichtstreue streut je Seed (0,44–0,71); es gibt keine automatische Auswahl des besten Seeds im Studio (Messung nur mit `qc-face` von Hand).
- 97 Bilder nur mit 1 Seed getestet; längere Clips (über 4 s) gibt es mit diesem Workflow nicht.
- Der Bogen-Vorschlag setzt das Referenzpaket des Charakter-Editors voraus (siehe oben).
- Windows nicht getestet (Custom Node `ComfyUI-LTXVideo`, LoRA-Datei und Pfade fehlen dort, siehe `PROJECT_STATUS.md`).
