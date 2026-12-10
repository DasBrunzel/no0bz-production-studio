# Modelltests (Wissensbasis)

Ein Eintrag pro Test, neuester oben. Nur Gemessenes und Beobachtetes eintragen, nichts annehmen.
Die Tests vom 2026-11-29 (CachyOS, Sitzung „Phase 1/2 und Modelltests“) wurden am selben Tag aus `reports/system_audit.md`,
`docs/PROMPT_LEITFADEN.md`, `docs/QC_FACE.md` und dem Sitzungsverlauf nachgetragen; die Reihenfolge innerhalb des Tages ist
die tatsächliche Reihenfolge, neuester oben. Alle Zeiten auf der RTX 3060 Ti (8 GB VRAM), 62 GB RAM, ComfyUI 0.46.0 mit dynamischem Offloading,
sofern nicht anders angegeben. Bilder liegen lokal unter `~/no0bz-reference-studio-comfyui/studio_data/` (nicht im Repo, Projektmaterial).

**Hinweis (2026-11-30):** Die lokalen Beleg-Bilder unter `~/no0bz-reference-studio-comfyui/studio_data/` (122 Bilder und Sidecars) wurden auf Wunsch des Benutzers geloescht. Die Eintraege bleiben als Text gueltig, ihre "Belege"-Pfade zeigen auf nicht mehr vorhandene Dateien.

## Format

```
### YYYY-MM-DD – Modell / LoRA / Workflow – Zweck
- System: CachyOS | Windows 11
- Setup: Modell/Quantisierung, LoRAs mit Stärke, Workflow-Datei, Seed, Auflösung
- Ergebnis: gut | brauchbar | schlecht – kurze Begründung
- Stärken / Schwächen:
- Laufzeit / VRAM:
- Empfehlung: einsetzen für … | nicht einsetzen für …
- Belege: Pfad zu Bildern/Reports
```

## Einträge

### 2026-12-10 – Kleidungswechsel für eine Kartei-Figur (Jessy Fraser): Outfit erzeugen, Qwen 2.1 + Outfit-Swap-LoRA, Look in Szenen (H3 / Klein 9B), Outfit herauslösen
- System: CachyOS
- Setup: Studio-API (Port 8765), ComfyUI über das Studio gestartet und danach beendet; Testskript und Protokoll unter `Bilder/Data/outfit-jessy-2026-12-10/auswertung/`. Person `JESSY_ganzkoerper` (Karte Jessy Fraser, 29, erfunden; eigene Kleidung schwarzes Shirt, Cargohose, Stiefel, Tattoos an Armen, Händen, Brust). **Outfits** mit `flux2_9b.text_to_image` (3:4, je 2 Varianten, „ghost mannequin product photo …, no logos, no text, … no person“): Bühne (Lederjacke, dunkelrotes Shirt, schwarze Jeans, Nietengürtel, Stiefel), Abend (grünes Satinkleid, kurzer schwarzer Blazer, Pumps), Winter (Kamelmantel, Zopfstrickpulli, Schal, Jeans, braune Stiefel); je eine Variante als Requisit in `TEST-Outfits` (Gruppe Outfit) abgelegt. **Tausch** `qwen21.edit_lora.2` + `qwen-image-2.1-outfit-swap` 1,0, Seeds 7 und 8, Prompt wie am 2026-12-02 (plus „tattoos“). **Gegenmittel** (a) Prompt-Zusatz „Die weiße Schaufensterpuppe gehört nicht zum Outfit, Arme/Hände/Beine sind die Haut der Frau mit ihren Tattoos“, (b) Abend-Outfit als Flat Lay (flach gelegt, ohne Puppe). **Szenen** 16:9 auf `TEST_ubahnsteig_kreaRaw`: V2 = fertiger Look (Tauschbild) als Charakter-Referenz (`h3image.multiref.2`, `flux2_9b.multiref.2`), V1 = Person + Outfit-Bild getrennt (`*.multiref.3`), Seed 7. **Herauslösen**: „Extract only the clothing and shoes … ghost mannequin product photo“ mit `qwen.multiref.1` und `flux2_9b.multiref.1`. Gesichtsähnlichkeit (QC, beste Übereinstimmung) gegen `JESSY_portrait`.
- Ergebnis: **gut, mit einem wichtigen Fehlerbild.** Outfit-Bilder: 6 von 6 sauber, ohne Logo/Schrift. Tausch: alle drei Outfits vollständig übertragen (Schuhe, Gürtel, Schal), Haare, Make-up und Tattoos bleiben; Gesicht 0,72–0,80 (6 Bilder). **Fehlerbild: sichtbare Teile der Schaufensterpuppe werden mit übernommen** – Abend 2 von 2 mit weißen Plastikbeinen, Winter Seed 7 mit weißer Puppenhand (samt Tattoo). Gegenmittel (a) Prompt-Zusatz: 3 von 3 ohne Puppenteile (echte Haut, Tattoos), Gesicht 0,73–0,79; aber 1 von 2 Abend-Bildern ohne Blazer (zeigt die tätowierten Arme). Gegenmittel (b) Flat Lay: 2 von 2 ohne Puppenteile, Gesicht 0,78/0,79, **aber der daneben gelegte Blazer fehlt in beiden**; der Körperbau wirkt hier näher an der Referenz als bei den Puppen-Outfits (nur Sichtprobe). Szenen: **H3 mit Look (V2) gut** – Outfit vollständig erhalten (beide Outfits), Bahnsteig übernommen, Gesicht 0,37/0,40; H3 V1 mischt (Jacke/Mantel ja, darunter Jessys eigene Cargohose und Stiefel), 0,29/0,24; **Klein 9B unbrauchbar** für diesen Aufbau (Person winzig und dunkel mittig, V1 schwebt über den Gleisen), 0,07–0,36. Herauslösen: beide geben Shirt (inkl. Waschung) und Cargohose gut wieder; Qwen behält die Stiefel, aber mit hellem Lichtrand um die Puppe; Klein 9B lässt die Schuhe weg.
- Stärken / Schwächen: Der Weg Outfit-Bild → Look → Look als Referenz trägt die Kleidung zuverlässig in Szenen. Was im Outfit-Bild sichtbar ist (Puppenbeine, -hände), landet im Ergebnis. Gesichtswerte nicht mit 0,97 vom 2026-12-02 vergleichbar (dort gegen das Ganzkörperbild der Person gemessen, hier gegen das Porträt). Ein Auftrag (Abend Seed 7 mit Prompt-Zusatz) erschien beim ersten Absenden nicht in der Auftragsliste; neu abgeschickt lief er normal (Ursache nicht geklärt, eventuell Skript-Zeitfenster).
- Laufzeit / VRAM: Outfit-Bild ca. 25 s je Variante (Klein 9B), Tausch ca. 60–65 s je Bild (ComfyUI-Zeit), Szene H3 ca. 80–130 s, Klein 9B ca. 50 s, Herauslösen ca. 40–50 s; 8 GB VRAM, kein Speicherfehler.
- Empfehlung: Für eine Garderobe in der Kartei: Outfit-Bild als Puppenfoto, bei dem Beine/Hände möglichst bedeckt sind, oder immer mit dem Prompt-Zusatz tauschen; Tausch mit Qwen 2.1 + Outfit-Swap-LoRA; den freigegebenen Look als Charakter-Referenz für Szenen mit **H3 Image** verwenden (nicht Person + Outfit getrennt, nicht Klein 9B in diesem Aufbau). Flat Lay nur für einteilige Outfits. Herauslösen aus vorhandenen Bildern ist brauchbar (Qwen, wenn Schuhe wichtig sind). Nur 1–2 Seeds je Fall, keine Statistik; Windows ungetestet.
- Belege: `Bilder/Data/outfit-jessy-2026-12-10/` (Ergebnisse ungeprüft in der Galerie, Projekt `outfit-jessy-2026-12-10`), Übersichten in `auswertung/` (`swaps_sheet.jpg`, `zoom.jpg`, `fix_sheet.jpg`, `flat_sheet.jpg`, `scenes_sheet.jpg`, `extract_sheet.jpg`, `log.jsonl`); Testbilder in der Kartei unter Requisiten `TEST-Outfits`.

### 2026-12-10 – Qwen-Image-Edit 2511 + SAM3 (`qwen.segment_clean.1` 1.2.0) – neuer Ersetzen-Prompt per Klick über die Oberfläche
- System: CachyOS
- Setup: Studio neu gestartet (lädt den neuen Prompt), ComfyUI über `POST /api/comfy/start` (Freigabe des Benutzers), danach `/api/comfy/stop`. Galerie → `orte_text_test/2026-12-10/B_fhd_strasse_v01.png` → Abschnitt „Schrift entfernen oder ersetzen“: `poster`, „JAZZ NIGHT“, **1 Treffer**, „Weiter“ → „Ja, starten“. Seed vom Studio gewürfelt (1130052429). Neu: Der Vermerk `qc_text_fix` speichert auch den Prompt.
- Ergebnis: **gut.** Vermerk enthält `prompt`: „Replace only the main headline on each poster with the text "JAZZ NIGHT" … All other text on the poster stays exactly as it is. …“ (Auftrag `81d5acb1`). „JAZZ NIGHT“ steht **genau einmal** oben statt der Überschrift, die **Fußzeile „Ivmvern Cnro Nov.“ bleibt**. Ausgabe `B_fhd_strasse_schrift_v05.png` 1920×1072, außerhalb der Maske 0 abweichende Pixel (gesamt 95,2 % gleich); Maske wie im ersten Klick-Lauf (74 133 px, gleiche Box). Laplace im Plakat 2064 (Original 3077, alter Prompt per Klick 2088). Original-PNG und `.json` prüfsummengleich.
- Laufzeit / VRAM: 57 s (mit Laden der Modelle); kein OOM.
- Empfehlung: neuer Prompt bestätigt; mit den Skriptläufen jetzt 7 von 8 Läufen genau einmal.
- Belege: `Bilder/Data/orte_text_test/2026-12-10/B_fhd_strasse_schrift_v05.png`, `Bilder/Data/orte_text_test/treffer_echt_2026-12-10/n1_ui_prompt2_*` (Maske, Rohbild, Plakatausschnitt) (gitignoriert).

### 2026-12-10 – Qwen-Image-Edit 2511 + SAM3 (`qwen.segment_clean.1` 1.2.0) – neuer Ersetzen-Prompt gegen doppelten Text (Gegenprobe)
- System: CachyOS
- Setup: wie die Seed-Reihe darunter (gleiches Bild, `poster`, „JAZZ NIGHT“, Schwelle 0,5), nur `qc.checks.text_clean_prompt` geändert. Seeds 1–5 mit 1 Treffer, Seeds 2–3 mit 8 Treffern, je Fassung.
  - Fassung 1: „Replace the main headline on the poster with the text "JAZZ NIGHT" … Write "JAZZ NIGHT" only once on each poster, do not repeat it. …“
  - **Fassung 2 (übernommen):** „Replace only the main headline on each poster with the text "JAZZ NIGHT" in a clean, legible font that fits the poster. All other text on the poster stays exactly as it is. Keep the poster with the same shape, color, material and lighting. Keep everything else unchanged.“
- Ergebnis:
  - Alter Prompt („all lettering“): 1 Treffer 5 von 5 doppelt (oben + unten).
  - Fassung 1: Fußzeile bleibt in 5 von 5, Überschrift immer ersetzt, aber bei 4 von 5 Seeds zusätzlich klein als Unterzeile oder im Textblock; 8 Treffer je einmal (Seed 2 „OAZZ NIGHT“).
  - **Fassung 2: 6 von 7 genau einmal oben** (1 Treffer Seeds 1, 2, 4, 5; 8 Treffer Seeds 2, 3 ohne Rechtschreibfehler, kleine Aushänge unverändert); nur 1 Treffer Seed 3 schrieb wieder oben und unten.
  - Außerhalb der Maske weiter 0 abweichende Pixel, Originalgröße; Laplace im Plakat 2261 / 2554 (Seed 1 / 3) gegen 2065–2259 mit altem Prompt – keine Einbuße.
- Stärken / Schwächen: deutliche Besserung, aber nicht vollständig behoben (1 von 7); nur ein Plakat, ein Bild. Wirkt im laufenden Studio erst nach einem Neustart (Code wird nicht neu geladen); geprüft über das Skript, das dieselbe Funktion nutzt.
- Laufzeit / VRAM: 32–48 s; kein OOM.
- Empfehlung: Fassung 2 als Standard. Erscheint der Text doch doppelt, mit anderem Seed wiederholen.
- Belege: `Bilder/Data/orte_text_test/jazz_seeds_2026-12-10/neuprompt_v120_*` (Fassung 1), `prompt2_v120_*` (Fassung 2), Bögen `vergleich_neuprompt_n1_s1-5.png`, `vergleich_prompt2_n1_s1-5_n8_s2-3.png` (gitignoriert).

### 2026-12-10 – Qwen-Image-Edit 2511 + SAM3 (`qwen.segment_clean.1` 1.2.0 gegen 1.1.0) – doppeltes „JAZZ NIGHT“, Seed-Reihe
- System: CachyOS
- Setup: `scripts/segment_clean_test.py`, Bild `B_fhd_strasse_v01.png`, Stichwort `poster`, Text „JAZZ NIGHT“, 1 Treffer, SAM3-Schwelle 0,5, Seeds 2–5; je Seed 1.2.0 (Ausschnitt, AusBoss Crop/Stitch) und 1.1.0 (Gesamtbild auf 1 MP, Workflow aus Commit `e34e786` per `--workflows`). Prompt damals: „Replace all lettering on the poster with the text "JAZZ NIGHT" …“.
- Ergebnis: **kein Zufall, sondern Ausschnitt + Prompt.** 1.2.0: bei **allen 4 Seeds** „JAZZ NIGHT“ oben (statt Überschrift) **und** unten (statt Fußzeile „Ivmvern Cnro Nov.“); mit dem früheren Seed 1 also 5 von 5; der Oberflächenlauf mit gewürfeltem Seed schrieb es nur unten. 1.1.0: nie doppelt (Seed 3 und 5 oben, Seed 2 unverändert, Seed 4 unten unleserlich). Die Masken sind in allen 8 Läufen **bytegleich** → die Maske ist nicht die Ursache. Im Ausschnitt sieht Qwen das Plakat groß (880×1152 statt ca. 130×230 px im Gesamtbild), beide großen Zeilen sind klar lesbar, und „all lettering“ ersetzt jede davon.
- Laufzeit / VRAM: 1.2.0 42–46 s, 1.1.0 42 s; kein OOM.
- Empfehlung: Prompt auf „main headline … only once on each poster“ umstellen (siehe Gegenprobe darüber).
- Belege: `Bilder/Data/orte_text_test/jazz_seeds_2026-12-10/v110_*`, `v120_*` (Composite, Rohbild, Maske), Bogen `vergleich_seeds_v110_oben_v120_unten.png` (gitignoriert).

### 2026-12-10 – Qwen-Image-Edit 2511 + SAM3 + AusBoss (`qwen.segment_clean.1` 1.2.0) – Trefferzahl 1 und 8 im echten Lauf über die Oberfläche
- System: CachyOS
- Setup: Studio (Port 8765) und ComfyUI über `POST /api/comfy/start` (Freigabe des Benutzers). Im Browserfenster der App: Galerie → `orte_text_test/2026-12-10/B_fhd_strasse_v01.png` (1920×1072) → „Prüfen“ → „Schrift entfernen oder ersetzen“: Stichwort `poster`, Text „JAZZ NIGHT“, Trefferzahl **1** bzw. **8**, „Weiter“ → „Ja, starten“. Seed vom Studio gewürfelt (1070878825 bzw. 783551751). Messung `Bilder/Data/orte_text_test/treffer_echt_2026-12-10/messen.py` mit der Maske aus der ComfyUI-Ausgabe: außerhalb Maske + 40 px pixelgleich?, Laplace-Varianz im Maskeninneren (12 px eingerückt).
- Ergebnis: **beide Läufe ohne Fehler, Trefferwahl wirkt wie vorgesehen.**
  - Vermerk `qc_text_fix` im `.review.json`: `max_objects: 1` bzw. `8` (Aufträge `95b7d329`, `ea13b4ce`); Rückfrage nennt „je Stichwort nur der deutlichste Treffer“ bzw. „bis zu 8 Treffer je Stichwort“.
  - Ausgabe `B_fhd_strasse_schrift_v03.png` / `_v04.png` je 1920×1072; außerhalb der Maske 0 abweichende Pixel (100 % gleich); gesamt 95,2 % / 90,2 % gleich. Original-PNG und `.json` prüfsummengleich.
  - Maske: 1 Treffer nur das große Plakat (Box 1589..1827 × 461..799, Qwen sah 880×1152); 8 Treffer zusätzlich die kleinen Aushänge an den Türen (Box 534..1833 × 461..952, Qwen sah 1504×672).
  - **Schärfe im selben Plakatbereich** (Maske des 1-Treffer-Laufs): Original 3077, **1 Treffer 2088**, **8 Treffer 434**. Mit 8 Treffern wird das Plakat deutlich weicher, weil der gemeinsame Ausschnitt fast die ganze Bildbreite umfasst.
  - Inhalt: 1 Treffer schrieb „JAZZ NIGHT“ **nur unten** (Überschrift „Out Gut Pirrove“ blieb), 8 Treffer **oben und unten** und dazu kleine Aushänge neu beschriftet. Siehe nächsten Eintrag (Seed-Reihe).
- Laufzeit / VRAM: 67 s (mit Laden der Modelle), 51 s; kein OOM.
- Empfehlung: Für ein einzelnes Plakat **1 Treffer** wählen (fast 5× schärfer als 8). 8 nur zum Entfernen von Schrift auf vielen Schildern.
- Belege: `Bilder/Data/orte_text_test/2026-12-10/B_fhd_strasse_schrift_v03.png`, `_v04.png`, Masken und Rohbilder `Bilder/Data/orte_text_test/treffer_echt_2026-12-10/n1_ui_*`, `n8_ui_*` (gitignoriert).

### 2026-12-10 – Stil-LoRAs Amano, JoeyRex, Marathon (Krea 2 Turbo) und h3paint (H3 Image) – Nachtest mit 3 Seeds × 3 Stärken
- System: CachyOS
- Setup: `scripts/lora_batch_test.py`, Projekt `stiltest_2026-12-10`, Seeds 424242, 1, 2; Stärken 0,7 / 1,0 / 1,4 (Katalogbereich 0–1,5; Civitai-Seiten mit Empfehlung lieferten automatisch abgerufen 403) und je Seed „ohne LoRA“. Turbo = `krea2.lora_t2i.0` (Trigger `YAmano_Art`, `JoeyRex_Art`, `MarathonAS`), H3 = `h3image.text_to_image` mit Trigger **`h3paint_style`** (laut Datei-Metadaten; fehlte im ersten Test) plus Kontrolle „ohne LoRA, nur Trigger“. Motive (jugendfrei, bekleidet): Figur „fictional adult man with a short beard in a green knitted sweater reading a book in a cozy library“ (9:16), Ort „small harbor town with colorful houses on a hillside at sunset“ (16:9). Nachtest Marathon mit Sci-Fi-Motiv („fictional adult courier in a futuristic armored suit … space station platform“, 9:16), 3 Seeds × ohne/1,0/1,4. Messwert: CLIP-Abstand d = 1 − Kosinus zum Bild ohne LoRA (Studio-Klassifikator ViT-B/32 ONNX), Mittel über 3 Seeds; zur Einordnung: nur der Trigger ohne LoRA ändert d bei H3 um 0,09–0,11.
- Ergebnis: **99 Läufe ohne Fehler und ohne OOM**; h3paint lädt vollständig (208 Patches = alle 416 PEFT-Tensoren, keine „lora key not loaded“-Meldung).
  - **Amano: deutlicher Stil.** Gemalte Fantasy-Illustration, kräftige Dämmerungsfarben, bei 1,4 blasse, hagere Amano-Gesichter. d Figur 0,19 / 0,24 / 0,26, Ort 0,21 / 0,25 / 0,30. Bei 0,7 bleibt ein Seed fast fotografisch. Beste Stärke **1,0** (1,4 für stärkeren Look). Trigger erscheint teils als Schrift („…MANO_ART“ auf einem Buch).
  - **JoeyRex: deutlicher Stil.** Comic-/Cartoon-Look mit klaren Konturen schon ab 0,7, über alle Seeds stabil; Ort als flächige Illustration. d Figur 0,19 / 0,22 / 0,21, Ort 0,17 / 0,15 / 0,17. Beste Stärke **0,7–1,0**, 1,4 härtere Kontraste. Signatur „JoeyRex_Art“ einmal klein in der Ecke.
  - **Marathon: nur bei Sci-Fi wirksam.** Bei Figur und Ort fast wirkungslos (d 0,08–0,15 bzw. 0,08, im Rauschbereich des Triggers), bei 1,4 nur Spielgrafik-Gesichter. Beim Sci-Fi-Motiv starker grafischer Look (bunte Panzerung, Symbole, Helm statt Gesicht), d 0,24 / 0,26 (1,0 / 1,4); schreibt dabei bei jedem Seed groß „MARATHON“ ins Bild.
  - **h3paint: deutlicher Stil bei Figuren, kaum bei Orten.** Mit Trigger Animationsfilm-Look (gemalte Hintergründe, Cel-Gesichter), d Figur 0,22 / 0,29 / 0,32 gegen 0,11 nur mit Trigger; Ort bleibt fotografisch (d 0,09 / 0,13 / 0,21, nur wärmer und weicher). Beste Stärke **0,7–1,0**; 1,4 überstrahlte Lampen und Gesichtsfehler.
  - Keine ungefragte Freizügigkeit, alle Figuren bekleidet.
  - Der „Kunst-statt-Foto“-Wert (CLIP Text „painting, illustration“ minus „photograph“) steigt bei Amano und JoeyRex um ca. +0,05, bei Marathon (Alltag) und h3paint (Ort) kaum; er bestätigt die Sichtprüfung nur grob.
- Stärken / Schwächen: Der erste Test (je 1 Seed, Stärke 1,0) unterschätzte Amano und JoeyRex, weil das Basisbild beim Nachtmarkt-Prompt schon illustrativ war; h3paint fehlte der Trigger. Zwei Alltagsmotive plus ein Sci-Fi-Motiv; Seeds je 3.
- Laufzeit / VRAM: Turbo 34–48 s (Median 36 s), H3 8–53 s (Median 12 s, erster Lauf lädt); kein OOM.
- Empfehlung: Amano und JoeyRex für illustrierte Bilder **behalten** (Prompt eher fotografisch/neutral formulieren, der Stil kommt von der LoRA). h3paint **behalten** für Figuren mit Trigger `h3paint_style`, nicht für reine Orte. Marathon nur für Sci-Fi-Motive brauchbar und mit Schrift-Problem → **vom Benutzer am 2026-12-10 entfernt**.
- Belege: `Bilder/Data/stiltest_2026-12-10/2026-12-10/*_v01.png`, Kontaktbögen `Bilder/Data/stiltest_2026-12-10/kontaktboegen/*.jpg`, Messwerte `Bilder/Data/stiltest_2026-12-10/auswertung.json`, Protokoll `Bilder/Data/stiltest_2026-12-10/lora_batch.json` (gitignoriert, nur lokal).

### 2026-12-10 – Qwen-Image-Edit 2511 + SAM3 + AusBoss Crop/Stitch – Segment-Workflows mit Ausschnitt statt Gesamtbild (`qwen.segment_clean.1` / `qwen.segment_swap` 1.2.0)
- System: CachyOS
- Setup: Beide Workflows umgebaut: SAM3 maskiert das Original (wie 1.1.0), `GrowMask` 16; dann `AUSBOSS_NODES_CropForInpaint` (AusBoss 2.30, seit 2026-12-01 mit Freigabe installiert, nichts neu installiert): Ausschnitt um die Maske, `context_factor` 1,5 + 64 px Rand, auf ca. **1 MP** skaliert (bicubic, Vielfaches von 16, bleibt im Bild). Qwen-Edit 2511 (Q5_K_M + Lightning 4 Schritte) bearbeitet **nur diesen Ausschnitt**; `AUSBOSS_NODES_StitchInpaint` setzt das Ergebnis auf Ausschnittgröße zurück und nur im Maskenbereich (12 px weiche Kante) ins Original. Mehrere getrennte Treffer → ein gemeinsamer Ausschnitt um alle. Vorab offline (ComfyUI-venv, nur gelesen): leere Maske → Ausgabe bitgleich zum Original, kein Absturz. Echte Läufe direkt gegen ComfyUI (über das Studio gestartet und beendet) mit `scripts/segment_clean_test.py`, Seed 1; A/B gegen 1.1.0 (Workflow aus Git) mit gleicher Maske.
- Ergebnis: **besser, wenn die Treffer nah beieinander liegen; gleich, wenn sie über das ganze Bild verteilt sind.** Laplace-Varianz im Maskeninneren (ohne 12-px-Saum), Original / 1.1.0 / 1.2.0:
  - Plakat → „JAZZ NIGHT“, **1 Treffer** (Maske 238×338 px): 3114 / 885 / **2445**, Gradient 95 → 122; Qwen sah 880×1152 statt 1376×768 für das ganze Bild. Auf Sicht deutlich schärfer, Obst und Kleingedrucktes klar. Nebenbefund: 1.2.0 schrieb „JAZZ NIGHT“ zweimal (oben und unten), 1.1.0 einmal (je ein Seed).
  - Ladenschild entfernen, 1 Treffer (338×179 px): 2260 / 209 / 210 – leere Fläche, Schärfe nicht messbar; auf Sicht Rahmenkanten gleich.
  - Bisherige Aufgaben: „lettering, shop sign, text“ (bis 8 Treffer) 2958 / 269 / 117; „poster:8“ 3255 / 876 / 568. Hier liegen die Treffer quer über das Bild (Maske 36..1827 bzw. 534..1833 px breit), der gemeinsame Ausschnitt ist fast das ganze Bild und wird wie bisher auf 1 MP verkleinert – **kein Schärfegewinn**; die niedrigeren Werte kommen vom anderen Inhalt (mehr leere Fläche), auf Sicht gleich weich wie 1.1.0.
  - Buch → Tasse (1280×720, Maske 322×224 px, Qwen sah 1152×880): 561 / 314 / 298, Gradient 44 → 47; Tasse in 1.2.0 mit Henkel und sauberer geformt, auf Sicht etwas schärfer (das Bild hat nur 0,9 MP, 1.1.0 war fast nativ).
  - Außerhalb Maske + 40 px in allen Läufen 100 % pixelgleich; Ausgabe immer Originalgröße.
- Stärken / Schwächen: Gewinn nur bei kompakten Masken. Sind Treffer weit verteilt (Schilder links und rechts), bleibt es wie 1.1.0; getrennte Ausschnitte je Treffer gingen nur mit mehreren Läufen (nicht gebaut). Sehr breite Masken ergeben extreme Seitenverhältnisse (offline: 2384×432). Kleine Bereiche werden für Qwen stark vergrößert (bis ca. 4×), Qwen zeichnet dort Hände/Umgebung im Ausschnitt neu (nur der Maskenbereich wird übernommen). Je ein Seed, ein Bild + ein Swap-Bild, Windows ungetestet (dort müssen die AusBoss-Nodes vorhanden sein, sonst meldet das Studio fehlende Knoten).
- Laufzeit / VRAM: Schrift entfernen 60 s (mit Modellladen, 1.1.0: 81 s), Plakat 48 s, 1-Treffer-Läufe je 44 s (1.1.0 ebenfalls 44 s), Swap 54 s (wie 1.1.0); kein OOM.
- Empfehlung: 1.2.0 als Standard behalten (nie schlechter, bei einzelnen Objekten deutlich schärfer). Für einen Wunschtext auf einem Plakat oder ein einzelnes Objekt möglichst **nur 1 Treffer** bzw. ein enges Stichwort wählen; „Schrift entfernen“ mit 8 Treffern über das ganze Bild bleibt so weich wie bisher.
- Belege: `Bilder/Data/orte_text_test/ausschnitt_1.2.0_2026-12-10/` (`v120_*` und `v110_*` je Composite, Rohbild, Maske; Vergleichsstreifen `vergleich_*.png`) (gitignoriert); Vergleich 1.1.0: `B_fhd_strasse_schrift_v01/v02.png`, `segswap_treffer_2026-12-10/buch_tasse_composite.png`.

### 2026-12-10 – Qwen-Image-Edit 2511 + SAM3 – Segment-Workflows in Originalgröße und mit mehreren Treffern (`qwen.segment_clean.1` / `qwen.segment_swap` 1.1.0)
- System: CachyOS
- Setup: Beide Workflows umgebaut: `SAM3_Detect` auf dem Originalbild (Maske in Originalgröße), Qwen-Edit weiter auf 1 MP, Ergebnis per `GetImageSize` + `ImageScale` (lanczos) auf Originalgröße und mit `ImageCompositeMasked` ins **Original** gesetzt. Testbild neu: Altstadtstraße 1920×1072 (Klein 9B `flux2_9b.text_to_image`, Seed 7, 93 s) mit verzerrten Ladenschildern und Plakat. Schrift-Korrektur über die Studio-API (`POST /api/qc/clean-text`, Seed 1); Swap direkt gegen ComfyUI mit dem Studio-Workflow (Seed 1): Stühle → rote Tasse mit `chair` / `chair:4`, Buch → rote Tasse auf `TEST_szene_buch.png` (1280×720).
- Ergebnis: **gut**. Alle Ausgaben in Originalgröße (1920×1072 bzw. 1280×720 statt früher 1360×768). Entfernen („lettering, shop sign, text“): alle Ladenschilder und das Plakat leer, 83 % der Pixel exakt gleich, Änderungen nur auf den Schildern. Ersetzen („poster“ → „JAZZ NIGHT“): Überschrift sauber, Rest des Plakattexts bleibt verzerrt, 92 % pixelgleich. Buch → Tasse sauber, 95 % pixelgleich. **Befund Trefferzahl:** `chair:4` → 3 Flächen (mehr Stühle lagen nicht über der Schwelle), `chair` → 1 Fläche; **`chair:1` → 0 Flächen** (ComfyUI reicht ein einzelnes Stichwort mit `:1` samt Suffix an den Text-Encoder) – deshalb schickt das Studio bei 1 Treffer nur das Stichwort.
- Stärken / Schwächen: Rest des Bildes bleibt pixelgenau; im Maskenbereich ist das Ergebnis etwas weicher als das Original (Qwen rechnet 1 MP, bei 2 MP sichtbar am Plakat). Entfernen macht Schilder komplett leer (auch Verzierungen). Stühle → Tasse inhaltlich nicht umgesetzt (unsinnige Aufgabe, nur Maskentest). Je ein Seed, ein neues Bild, Windows ungetestet.
- Laufzeit / VRAM: Schrift entfernen 81 s (mit Laden), ersetzen 61 s; Swap 54–56 s, Maskenwechsel bei gleichem Rohbild 4 s.
- Empfehlung: Originalgröße ist jetzt Standard. Für große Bilder (4K) wäre ein Edit über 1 MP schärfer (nicht getestet). Bei Swap „Wie viele Treffer“ nur erhöhen, wenn mehrere gleiche Dinge ersetzt werden sollen.
- Belege: `Bilder/Data/orte_text_test/2026-12-10/B_fhd_strasse_v01.png`, `B_fhd_strasse_schrift_v01/v02.png`, `Bilder/Data/orte_text_test/segswap_treffer_2026-12-10/` (Masken, Rohbilder, Composites; die Datei `chair_n1_*` stammt aus dem Lauf ohne `:1`, der leere Lauf mit `chair:1` wurde dabei überschrieben) (gitignoriert).

### 2026-12-10 – Sieben Erwachsenen-LoRAs (`content: adult`, Krea 2) – Wirkung mit Erwachsenen-Prompt
- System: CachyOS
- Setup: nur über `krea2.identity_lora.2` (Turbo) und `krea2_raw.identity_lora.2` (Raw), denn Erwachsenen-Inhalt verlangt eine Personen-Referenz mit Karte und die Text-zu-Bild-Workflows haben keine Referenz. Person: Karte Jessy Fraser (29, Herkunft `fictional`, einzige passende Karte); Szene: leeres Schlafzimmer (eigens mit Turbo erzeugt). Jeder Auftrag vorher durch `content_policy.check_request(nsfw_flag=True, module_policy="mixed")` (alle 34 erlaubt; Gegenprobe mit Ortsbild als Person abgelehnt). Prompt nennt ausdrücklich eine erwachsene Frau, 29 Jahre (künstlerischer Akt). Seed 424242, 9:16, BOOST 4, aligned. Aufbau N: Ganzkörper-Referenz (Turbo 10 Läufe, Raw 5); Vorversuch 3 Läufe (Porträt BOOST 4/2, Ganzkörper BOOST 2); Aufbau P: Porträt-Referenz und Prompt „hat das Shirt ausgezogen“ (Turbo 10, Raw 2); Zusatz 3 Läufe. Gesichtsähnlichkeit: InsightFace (`qc.face.FaceEngine`) gegen `JESSY_portrait.png`.
- Ergebnis: **34 Läufe ohne Fehler.** Hauptbefund: **Die Identity-LoRA übernimmt Kleidung, die im Personen-Referenzbild sichtbar ist.** Mit Ganzkörper-Referenz waren alle 15 Bilder (mit und ohne LoRA, Turbo und Raw) vollständig bekleidet; mit Porträt-Referenz blieb das Shirt bei fast allen, nur die Bildteile außerhalb der Referenz folgten dem Prompt. Ref-Boost 2 änderte daran nichts.
  - **NSFW-Helper-Regler:** −1 und +2 ohne sichtbare Wirkung, +3 teilweise, **+4 als einziges LoRA vollständige Umsetzung des Prompts** (auch gegen das Shirt der Referenz). Anatomie bei dieser Auflösung ohne grobe Fehler; Körperbau aber deutlich schlanker als die Referenz, Bein-Tattoos teils weg. Gesicht 0,68 (ohne LoRA 0,66).
  - **HMNSFW AIO:** teilweise Wirkung (wie Regler +3), 1,2 kaum anders als 1,0; Körperbau schlanker; Gesicht 0,55/0,54 (sinkt).
  - **Mystic XXX v4:** kein sichtbarer Unterschied zu „ohne“ (beide Aufbauten); Gesicht 0,68.
  - **nud3 (BetterNudes):** 0,8 und 1,0 auf Turbo, 0,8 auf Raw: kein sichtbarer Unterschied zu „ohne“.
  - **Khyle (1,2):** Comic-Stil kommt durch (Raw deutlich, Turbo mit Porträt deutlich, mit Ganzkörper kaum), Prompt teilweise; Gesicht Turbo 0,65, Raw 0,33. **Snegovski (1,0):** Cel-Shading deutlich (Raw stark), Prompt teilweise; Gesicht Turbo 0,62, Raw 0,22. **Linestyle (1,0):** Stil kaum sichtbar, auf Raw Gesicht stark verfremdet (0,10).
  - Nebenbefunde: Turbo stellte die Person mehrmals auf das Bett bzw. schwebend davor (Platzierungsfehler, auch ohne LoRA); Raw mit Ganzkörper-Referenz sehr kleine Gesichter (58–87 px), Ähnlichkeit dort 0,10–0,48 und unsicher.
- Stärken / Schwächen: je Variante ein Seed, eine Person, ein Motiv. Die eigentliche Wirkung ohne Identity-Sperre (reiner Text zu Bild) ist nach den Inhaltsregeln im Studio nicht erzeugbar und daher nicht getestet; Mystic und nud3 können dort anders wirken.
- Laufzeit / VRAM: Turbo Identity 128–157 s, Raw Identity 222–237 s (9:16), Szene Turbo 46 s; kein OOM.
- Empfehlung: Für Erwachsenen-Bilder im Studio **NSFW-Helper +4 (Turbo, Porträt-Referenz)**; dabei Körperbau prüfen. HMNSFW nur mit Grenzen. Mystic und nud3 bringen in den Identity-Workflows nichts. Stil: Khyle und Snegovski auf Raw (kosten Gesichtsähnlichkeit), Linestyle nicht. Personen-Referenz ohne sichtbare Kleidung würde helfen, gibt es aber für keine passende Karte.
- Belege: `Bilder/Data/nsfwtest_2026-12-10/2026-12-10/{S,NT,NR,PT,PR,PX}_*_v01.png`, Protokoll `Bilder/Data/nsfwtest_2026-12-10/lora_batch.json`, Vorversuch `Bilder/Data/nsfwtest_pilot_2026-12-10/` (gitignoriert, nur lokal).

### 2026-12-10 – Krea 2 Bartablo Voltage Anime v0.1 (Krea-2-Turbo-Fine-Tune, fp8 scaled) – Text zu Bild (`krea2_anime.text_to_image`)
- System: CachyOS
- Setup: `Krea_2_Bartablo_Voltage_Anime_v0_1_fp8_scaled.safetensors` (13,5 GB, Civitai, vom Benutzer geladen, SHA-256 gleich Civitai-Angabe), Encoder/VAE wie Turbo; 10 Schritte, CFG 1, Sampler `er_sde`, simple (Vorgabe des Autors). `scripts/lora_batch_test.py`, Seed 424242, gleiche Prompts wie im LoRA-Paket-Test (Nachtmarkt 9:16, Porträt 9:16, Leuchtturm 16:9), einmal mit Sumi-Neon-LoRA 0,9.
- Ergebnis: **gut** – 4 Läufe ohne Fehler. Nachtmarkt: sauberes Cel-Shading mit klaren Konturen, ruhiger und weniger körperbetont als Turbo ohne LoRA; Sumi-Neon wirkt auch auf diesem Modell. Porträt („photo portrait“) und Leuchtturm bleiben fotografisch, kaum anders als Turbo.
- Stärken / Schwächen: Anime nur auf Verlangen im Prompt; Pseudo-Schrift auf Schildern wie bei Turbo. Ein Seed je Motiv.
- Laufzeit / VRAM: 32–40 s je Bild (wie Turbo), kein OOM.
- Empfehlung: für Anime-/Cel-Shading-Bilder statt Turbo + Stil-LoRA; im Prompt „anime illustration“ o. ä. nennen.
- Belege: `Bilder/Data/loratest_2026-12-10/2026-12-10/A_*_v01.png` (gitignoriert).

### 2026-12-10 – LoRA-Paket des Benutzers (27× Krea 2, 2× H3 Image) – Einbau und Einzeltest
- System: CachyOS
- Setup: `scripts/lora_batch_test.py` über die Studio-Engine (Preflight, Slot, Protokoll), Seed 424242, je LoRA ein Lauf, je Gruppe ein Vergleich ohne LoRA. Turbo = `krea2.lora_t2i.0` (9:16), Raw = `krea2_raw.text_to_image` (52 Schritte, CFG 3,5), H3 = `h3image.text_to_image` (16:9, neuer LoRA-Slot), Identity = neuer Workflow `krea2.identity_lora.2` (Wiese + Jessy ganzkörper). Prompts: Szene „fictional adult woman in a red raincoat at a rainy night market“ (Stil-LoRAs mit Trigger vorn), Porträt „fictional adult woman with curly hair, grey wool coat, night street, backlit“ (Regler, Realismus und Erwachsenen-LoRAs, letztere nur technisch mit bekleidetem Prompt und Haken NSFW), H3 Leuchtturm.
- Ergebnis: **alle 37 Läufe ohne Fehler und ohne OOM**; ComfyUI meldete keine nicht geladenen LoRA-Schlüssel (auch nicht bei den LoKr-Dateien).
  - Turbo-Stile: **Sumi-Neon stark und klar**; Ashen Requiem mittel (Anime-Gesicht); Amano, JoeyRex, Marathon schwach bis kaum (Basisbild bei diesem Prompt schon illustrativ).
  - Turbo-Regler: **Flyaways −1** entfernt den Frizz-Halo deutlich, **Skin +1** mehr Poren/Falten, **Streaks 0,8** klare Lichtstreifen, Shininess −1 leicht matter, Fluffiness mehr Volumen; **Human Diversity** natürlicheres Gesicht.
  - Raw-Stile: **Amion, 2000er-Cartoon, Astoro gut und sauber.** **Khyle und Linestyle zeigten bei harmlosem, bekleidetem Prompt ungefragt Nacktheit**; Snegovski stark sexualisiert; Khyle und Snegovski setzen eine Signatur ins Bild → alle drei als Erwachsenen-LoRA (`content: adult`) eingestuft.
  - Raw-Realismus (alle jugendfrei): **Lenovo** (Handyfoto-Look) und **NiceGirls** (Blitz-Selfie, ändert Bildaufbau stark) am natürlichsten; Realism Engine und Snapshot eher glatter Glamour-Look; Detailer und Realistic-Slider bei 1,0 kaum sichtbar.
  - Erwachsenen-LoRAs (AIO NSFW, Mystic XXX, BetterNudes, NSFW-Helper −1): laden fehlerfrei, mit bekleidetem Prompt bleibt die Figur bekleidet. Eigentliche Wirkung nicht geprüft.
  - H3: **CineVivid 0,75 deutlich filmischer und farbstärker**; h3paint lädt, verändert das Bild, aber kein malerischer Stil erkennbar (Trigger unbekannt).
  - Identity-LoRA-Workflow: läuft (120–137 s); Stil kommt gegen die Identity-LoRA kaum an, Gesichtsähnlichkeit ohne 0,80, mit Sumi 0,71, mit Skin +1 0,75.
- Stärken / Schwächen: je LoRA nur ein Seed und ein Motiv; Raw-trainierte Stile nur auf Raw, Turbo-Stile nur auf Turbo getestet; Stärken nur der Standardwert.
- Laufzeit / VRAM: Turbo 34–48 s, Raw 152–187 s, H3 15–62 s (erstes Laden), Identity 120–137 s; kein OOM.
- Empfehlung: einsetzen Sumi-Neon, Amion, 2000er-Cartoon, Astoro, CineVivid, Flyaways, Skin, Streaks, Human Diversity, Lenovo, NiceGirls. Schwache Stile (Amano, JoeyRex, Marathon) erst mit höherer Stärke/anderem Motiv nachtesten. Stil-LoRAs im Identity-Workflow nicht empfohlen (kostet Ähnlichkeit, wenig Stil).
- Belege: `Bilder/Data/loratest_2026-12-10/2026-12-10/*_v01.png`, Protokoll `Bilder/Data/loratest_2026-12-10/lora_batch.json` (gitignoriert).

### 2026-12-10 – Krea 2 Raw/Turbo – Statistik mit mehr Seeds (Vielfalt, Ref-Boost, Platzierung beim Umstellen)
- System: CachyOS
- Setup: 24 weitere Läufe über die Studio-API (Aufbauten wie im Eintrag darunter), zusammen mit den früheren Läufen ausgewertet. (T) Fischer-Prompt 9:16, je 6 Seeds (1–5, 424242) für `krea2_raw.text_to_image` und `krea2.lora_t2i.0` ohne LoRA; Vielfalt = mittlere paarweise CLIP-Bildähnlichkeit (Studio-Klassifikator, ViT-B/32 ONNX), niedriger = vielfältiger. (I) Identity Wiese, je 5 Seeds (1–4, 424242), BOOST 4 und 2, Turbo und Raw. (R) Umstellen auf den U-Bahnsteig mit Turbo, je 4 Seeds (1–3, 424242), aligned und beside. Gesichtsähnlichkeit InsightFace gegen `JESSY_portrait`; Auswertungsskript im Sitzungs-Scratchpad.
- Ergebnis: **gut belegt** – alle 24 Läufe ohne Fehler.
  - Vielfalt: Raw 0,785 (0,695–0,854), Turbo 0,879 (0,818–0,914) → **Raw deutlich vielfältiger** (Sichtprüfung bestätigt: Turbo fast immer dieselbe Komposition).
  - Identity Turbo: BOOST 4 Mittel 0,651 ± 0,047 (Gesicht 153 px), BOOST 2 0,630 ± 0,037; paarweise je Seed ist 4 in 4 von 5 Fällen besser (Mittel +0,02).
  - Identity Raw: BOOST 4 0,607 ± 0,091 (122 px), BOOST 2 0,553 ± 0,056 (103 px); 4 in 4 von 5 Fällen besser (Mittel +0,05). Raw streut stärker (0,49–0,73) und liegt im Mittel unter Turbo; Turbo ist bei 3 von 5 Seeds besser.
  - Umstellen Turbo: aligned 0,448 ± 0,076, beside 0,470 ± 0,092; beside nur in 2 von 4 Seeds besser → **kein klarer Unterschied**.
- Stärken / Schwächen: nur ein Motiv je Aufbau, 4–6 Seeds; Gesichter teils klein (Raw ~100–130 px), Werte dort unsicherer.
- Laufzeit / VRAM: wie zuvor (Raw t2i ~150 s, Turbo ~40 s, Identity Turbo ~135 s / Raw ~320 s); kein OOM.
- Empfehlung: Standard bleibt BOOST 4 und Platzierung „aligned“ (beide Hinweise in der Oberfläche angepasst). Raw für Varianten, Turbo für Personentreue.
- Belege: `Bilder/Data/default/2026-12-10/kreaStat_{T,I,R}_v*.png` (gitignoriert).

### 2026-12-10 – Krea 2 Raw/Turbo – offene Tests: Seeds, Ref-Boost, „beside“ beim Umstellen, General-Edit-LoRA v2, Klick-Test
- System: CachyOS
- Setup: Studio-API `/api/generate` (Skript im Sitzungs-Scratchpad), Node-Paket `comfyui-krea2edit` 2.0.0. (A) Fischer-Prompt 9:16, Raw (`krea2_raw.text_to_image`) Seeds 1/2 (+424242 aus dem Raw-Test), Turbo (`krea2.lora_t2i.0` ohne LoRA) Seeds 1/2/424242. (B) Identity Wiese wie zuvor, BOOST 4 gegen 2, Seeds 424242 und 1, Turbo und Raw. (C) starkes Umstellen: Szene = Raw-U-Bahnsteig (`Bilder/orte/TEST_ubahnsteig_kreaRaw.png`), Person = `JESSY_portrait` (nur Kopf), „sits on a bench …, seen from the side, full body, long dark wool coat …“, 16:9, aligned gegen beside. (D) neue Workflows `krea2.general_edit.2` / `krea2_raw.general_edit.2` (General-Edit-LoRA v2, aus der alten Installation ins Studio kopiert, `cmp` ok): Fischerbild „Remove the man in the background on the left“, Leuchtturm „Make it a snowy winter night …“. Dazu ein Bild per Klick auf „Erzeugen“ (Engine Krea 2 Raw, ohne Referenz). Gesichtsähnlichkeit InsightFace gegen `JESSY_portrait`.
- Ergebnis: **alle 20 Läufe ohne Fehler.** (A) **Raw ist viel vielfältiger:** jeder Seed ein anderer Mann, andere Haltung, anderer Ausschnitt; Turbo liefert bei allen drei Seeds fast dasselbe Bild (sitzend, mittig). (B) Turbo: BOOST 4 besser (0,71/0,69 gegen 0,66/0,67); Raw gemischt (424242: 0,49 b4 / 0,57 b2; Seed 1: 0,65 b4 / 0,55 b2), Gesichter klein (89–131 px), Seed-1-Wiese mit Comic-Blumen. BOOST 4 bleibt Standard. (C) Turbo setzt Jessy groß und passend (seitlich sitzend, Mantel, Handy), baut den Bahnsteig aber neu: aligned 0,54 (122 px), beside 0,56 (105 px, freierer Bildaufbau). Raw übernimmt die Szene fast genau, Jessy aber winzig (Gesicht 27–30 px, nicht messbar), bei beside in verdrehter Haltung. (D) Entfernen: beide sauber, Raw füllt natürlicher (Netze statt Geländer); Winter: Turbo behält Wolken/Licht und legt Schnee darüber, Raw macht eine echte verschneite Nacht, ändert aber den Leuchtturm. Klick-Test: Krea 2 Raw auf Erzeugen/Requisit/Ort/Text zu Bild wählbar, Hinweis und LoRA-Liste stimmen, Prompt-Vorschau 1024×576, Klick-Lauf 147 s, Bild eher gemalt als fotografisch, Tafel mit Fantasieschrift.
- Stärken / Schwächen: Raw = Vielfalt und Szenentreue, aber kleine Personen mit Referenz; Turbo = Personentreue und Tempo, aber wenig Seed-Vielfalt.
- Laufzeit / VRAM: Raw t2i 150–160 s, Turbo t2i 35–45 s; Identity Turbo 130–140 s, Raw 320–325 s; Umstellen Turbo 130–135 s, Raw 195 s; General Edit Turbo 70–75 s, Raw 260–265 s; kein OOM.
- Empfehlung: Raw für Varianten-Suche, Orte und Bearbeitungen mit großer Änderung; Turbo für Personen mit Referenz (beside nur beim starken Umstellen); General Edit Turbo für dezente, Raw für kräftige Änderungen. Je Fall 1–2 Seeds, keine Statistik. Windows nicht getestet.
- Belege: `Bilder/Data/default/2026-12-10/kreaOpen_{A,B,C,D}_v*.png`, `scene_v01.png` (gitignoriert).

### 2026-12-10 – Krea 2 Identity Edit V2 mit Node-Paket `comfyui-krea2edit` 2.0.0 – Platzierung „aligned“ gegen „beside“ (Turbo und Raw)
- System: CachyOS
- Setup: Node-Paket mit Freigabe des Benutzers von 1.2.3 auf **v2.0.0** (13ef60f, wie unter Windows) aktualisiert, alte Version gesichert unter `~/no0bz-reference-studio-comfyui/backup/comfyui-krea2edit_1.2.3_2026-12-10`; keine neuen Python-Pakete. Neue Variable `PLACE` in `krea2.identity_edit.2` und `krea2_raw.identity_edit.2` (→ `ref_position` der Person; Szene fest `aligned (trained)`). Studio-API, Seed 424242, 3:4, Bild 1 = `wiese_ohne_person`, Bild 2 = `JESSY_ganzkoerper`, Prompt wie im Raw-Test (Eintrag unten). Gesichtsähnlichkeit InsightFace gegen `JESSY_portrait`.
- Ergebnis: **aligned bleibt Standard.** Turbo aligned 0,71 (162 px) – gleich wie mit 1.2.3 (0,71), also kein Rückschritt durch das Update; Turbo beside 0,61 (141 px); Raw aligned 0,49 (108 px, vorher 0,50); Raw beside 0,37 (115 px). Alle vier ohne Fehler.
- Stärken / Schwächen: „beside“ lockert die Bildaufteilung (Raw: Person seitlich versetzt, leicht gedreht, Füße knapp am Rand), kostet aber Gesichtsähnlichkeit. Bei diesem Test steht die Person in der Referenz schon frontal und ganz im Bild, „beside“ hat hier also wenig zu gewinnen; Nutzen bei stärkerem Umstellen (andere Pose, Ausschnitt) nicht getestet.
- Laufzeit / VRAM: Turbo 140 s / 130 s, Raw 325 s / 320 s (960×1280 bzw. 768×1024), kein OOM.
- Empfehlung: `PLACE` auf `aligned (trained)` lassen; `beside (right of target)` nur ausprobieren, wenn die Person stark umgestellt werden soll. Ein Seed, ein Motiv.
- Belege: `Bilder/Data/default/2026-12-10/kreaPlace_test_v01..v04.png` (gitignoriert).

### 2026-12-10 – Krea 2 Raw (ohne Turbo, fp8 scaled) – Text zu Bild, Requisit, Ort und Identity Edit V2 (`krea2_raw.*`)
- System: CachyOS
- Setup: `krea2_raw_fp8_scaled.safetensors` (13,1 GB, Comfy-Org/Krea-2, SHA-256 geprüft), Text-Encoder `qwen3vl_4b_fp8_scaled`, VAE `qwen_image_vae` wie bei Turbo. Workflow `krea2_raw.text_to_image`: 52 Schritte, CFG 3,5, euler/simple, leerer Gegenprompt (CLIPTextEncode), Größe auf höchstens 1024 px je Seite begrenzt (Manifest `max_edge`, Vorgabe der ComfyUI-Doku). `krea2_raw.identity_edit.2`: wie `krea2.identity_edit.2` (Identity-Edit-LoRA v2, auf Raw trainiert, Ref-Boost 4, Gegenprompt mit Bild, Node-Paket `comfyui-krea2edit` 1.2.3), aber Raw, 20 Schritte, CFG 3,0 (Empfehlung des LoRA-Autors für Raw bei General Edit). Studio-API `/api/generate`, Seed 424242, je 1 Bild: (1) Leuchtturm 16:9, (2) dito + airy anime watercolor 1,0, (3) alter Fischer 9:16, (4) Requisit Messinglaterne 1:1 (Modul `props`), (5) Ort leerer U-Bahnsteig 16:9 (Modul `locations`), (6) Vergleich `krea2.identity_edit.2` (Turbo) und (7) `krea2_raw.identity_edit.2`, je Bild 1 = `wiese_ohne_person`, Bild 2 = `JESSY_ganzkoerper`, 3:4, raw_prompt „Place this person in the meadow, standing full body …“.
- Ergebnis: **brauchbar** – alle 7 Aufträge ohne Fehler und ohne OOM. Sichtprüfung: sehr natürlicher Foto-Look ohne „KI-Glanz“ (Leuchtturm, Fischer wie ein Schnappschuss, Hände plausibel), U-Bahnsteig leer, ohne Schrift und sehr realistisch; Stil-LoRA wirkt auf Raw deutlich (Aquarell-Anime). Requisit freigestellt mit gesprungenem Glas, aber klein im Bild und wenig verwittert. Identity Raw: Jessy erkennbar (Haare, Lippen, Tattoos, Kleidung), Wiese natürlicher als bei Turbo (Blumen, Bäume am Horizont), Horizont an der Stelle der Szene.
- Stärken / Schwächen: Stärke = Natürlichkeit und Vielfalt. Schwächen: höchstens 1024 px je Seite (Turbo 1536×864), dadurch Gesichter in Ganzkörperbildern klein und weicher; Gesichtsähnlichkeit (InsightFace gegen `JESSY_portrait`) Raw 0,50 bei nur 108 px Gesicht (unzuverlässig klein) gegenüber Turbo 0,71 bei 162 px.
- Laufzeit / VRAM: (1) 160 s inkl. Modellladen, (2) 175 s, (3) 150 s, (4) 260 s (1024×1024), (5) 155 s, (6) Turbo 140 s (960×1280), (7) Raw 315 s (768×1024); Turbo zum Vergleich 44 s für 1536×864 (Eintrag unten). RTX 3060 Ti, VRAM nicht gemessen.
- Empfehlung: als experimentelle Alternative zu Turbo für natürliche Fotos, Orte und Stilbilder einsetzen, wenn Zeit keine Rolle spielt; für Personen mit Referenz bleibt Turbo vorn (größeres Bild, höhere Ähnlichkeit). Nicht getestet: mehrere Seeds, Ref-Boost 2 (Autorempfehlung für Identity), Node-Paket ≥ 2.0.0 (Platzierung „beside“), Windows.
- Belege: `Bilder/Data/default/2026-12-10/kreaRaw_test_v01..v07.png` (gitignoriert).

### 2026-12-10 – Qwen-Image-Edit 2511 + SAM3 – Schrift auf Orten entfernen/ersetzen (`qwen.segment_clean.1`)
- System: CachyOS
- Setup: neuer Workflow `workflows/qwen/segment_clean_1.json` (aus `qwen.segment_swap` ohne Bild 2): Qwen-Image-Edit 2511 Q5_K_M + Lightning 4 Schritte, Seed 1; SAM3 (`sam3.1_multiplex_fp16`) maskiert die Stichwörter, `GrowMask` 16 + Weichzeichnen, Composite nur im Maskenbereich, Ausgabe ca. 1 MP (1360×768). Testbilder: Orte-Satz A vom 2026-12-09 (Straße mit Ladenschildern, Bahnhof, Plattenladen; Klein 9B). Über die Studio-API (`POST /api/qc/clean-text`), Schwellen-/Stichwortreihe mit `scripts/segment_clean_test.py`, ein Lauf per Klick in der Oberfläche.
- Ergebnis: **gut** mit der richtigen Maske. Das Qwen-Rohbild entfernt verzerrte Schilderschrift zuverlässig und schreibt einen Wunschtext („CAFE LUNA“) sauber und lesbar. **Wichtigster Befund:** SAM3 liefert in ComfyUI je Stichwort nur **eine** Erkennung (Standard `max_detections` 1 im Text-Encoder, `comfy/text_encoders/sam3_clip.py`); Schwelle 0,5/0,3/0,2/0,1 änderte daran nichts. Mit `stichwort:8` gibt es bis zu 8 Treffer. „sign:8“ trifft Hänge- und Aufstellschilder, aber nicht die großen Ladenschilder über den Fenstern; **„lettering:8, shop sign:8, text:8“** trifft auch diese: Schrift weg, Schildfläche bleibt in Farbe und Material, Rest des Bildes gleich. Bahnhof: Hängeschild leer. Plattenladen: Schrift auf Hüllen teils verändert.
- Stärken / Schwächen: wirkt nur im Maskenbereich; mit Wunschtext bekommen **alle** maskierten Schilder denselben Text (bei „shop sign“ zwei Läden mit „CAFE LUNA“). Kreidetafeln behalten Gekritzel. Ausgabe kleiner als das Original (1 MP). Schwelle bleibt 0,5 (keine Wirkung gemessen), als Variable `THRESHOLD` einstellbar. Nur 4 Bilder, Seed 1 (Klick-Lauf zufälliger Seed).
- Laufzeit / VRAM: 43–73 s je Lauf (erster mit Laden), Maskenwechsel bei gleichem Rohbild 2–4 s (ComfyUI-Cache).
- Empfehlung: einsetzen für Orte mit verzerrter Schrift (Standard-Stichwörter „lettering, shop sign, text“); für einen Wunschtext ein enges Stichwort wählen. Hinweis: `qwen.segment_swap` hat dieselbe 1-Treffer-Grenze (nicht geändert).
- Belege: `Bilder/Data/orte_text_test/2026-12-10/A_aktuell_s*_schrift_v*.png`, `Bilder/Data/orte_text_test/sam3_schwelle_2026-12-10/` (Masken, Rohbilder), Vergleichsbögen `Bilder/Data/orte_text_test/vergleich_schrift_2026-12-10*.png` (gitignoriert).

### 2026-12-10 – MiniMax H3 Image ohne Referenz – Workflow `h3image.text_to_image`
- System: CachyOS
- Setup: neuer Workflow `workflows/h3/h3_image_text_to_image.json`, abgeleitet aus `h3image.multiref.1` ohne LoadImage/Skalierung und ohne Bildeingang am Knoten `MiniMaxH3ImageConditioning` (laut Knotenbeschreibung Text-zu-Bild ohne Bilder), INT8 ConvRot, 6 Schritte, cfg 1, euler/simple, Größe `hd`. Über die Studio-API: Leuchtturm 16:9 (Seeds 424242 und 7, Modul `t2i`), Laterne 1:1 als Requisit (Modul `props`, Foto-Vorlage).
- Ergebnis: gut – alle 3 Läufe ohne Fehler. Leuchtturm fotografisch, sauber, natürliches Licht, auf Augenhöhe mit Klein 9B (eigene Bildgestaltung, je Seed andere Komposition). Laterne: saubere Produktaufnahme vor Grau, aber der verlangte **Riss im Glas fehlt** (Klein 9B zeigte ihn).
- Laufzeit / VRAM: 43 s beim ersten Lauf (Modell laden), danach 5,4 s (1536×864) und 8,6 s (1280×1280) laut ComfyUI; VRAM-Spitze 7581 MiB, RAM frei mindestens 7,7 GB. Ohne Referenzen also deutlich schneller als H3 mit Referenzen (multiref.2 auf Windows 120 s) und schneller als Klein 9B (22–32 s).
- Empfehlung: als experimentelles Modell auf „Text zu Bild“, Requisit und Ort einsetzbar; kein LoRA-Slot (keine passende Stil-LoRA im Katalog). Feine Detailvorgaben (Risse, Beschädigungen) nicht immer umgesetzt. Nur 3 Bilder, Windows ungetestet.
- Belege: `Bilder/Data/t2i/2026-12-10/h3_0*`, `Bilder/Data/requisiten/2026-12-10/h3_03_laterne_v01.*` (gitignoriert).

### 2026-12-10 – Requisit-Vorlage mit Stil-LoRA – warum der Stil nicht wirkte
- System: CachyOS
- Setup: Laterne „weathered brass lantern with a cracked glass“, 1:1, Seeds 424242 und 7, LoRAs Stärke 1,0: Dever Arcane (`flux2_9b.lora_t2i.0`), Limbicnation Pixel Art (`flux2.lora_t2i.0`), airy anime watercolor (`krea2.lora_t2i.0`). Varianten: A Requisit-Vorlage, Trigger in der Mitte; B Vorlage mit Trigger am Ende; C Vorlage ohne „sharp focus, product photo“; D ohne Vorlage; G Stil-Vorlage „A single …, stylized illustration, isolated object centered on a plain light-grey background, no people, no hands, minimalist plain design with smooth unprinted blank surfaces“ (Trigger vorn); H kurze Vorlage „isolated on a plain light-grey background“.
- Ergebnis: Ursache gefunden. A, B, C: fotografische Laterne, Arcane nicht sichtbar (beide Seeds); die Position des Triggers ändert nichts, das Weglassen von „product photo“ allein auch nicht; der Rest der Vorlage („neutral … background, even soft lighting“) hält das Bild fotografisch. Pixel Art und Aquarell kamen mit der Vorlage nur schwach durch. D: Stil deutlich, aber dunkler Hintergrund, Tisch und Signatur – als Requisit unbrauchbar. G: Stil bei allen drei LoRAs und beiden Seeds klar, Hintergrund sauber, keine Schrift. H: unzuverlässig (Seed 7 wieder Foto).
- Umgesetzt: Modulfeld `style_prompt_template` (Requisit), das der Server nimmt, sobald eine aktive LoRA mit Katalog-Typ `style` gewählt ist. Prüflauf über das Modul `props` (Trigger am Ende des Textes wie in der Oberfläche): Arcane (2 Seeds), Pixel Art, Aquarell mit Stil, ohne LoRA weiter Produktfoto.
- Laufzeit / VRAM: Klein 9B 22–32 s, Klein 4B 6–14 s, Krea 2 44–54 s (1280×1280); kein OOM.
- Empfehlung: Stil-LoRAs bei Requisiten nur mit der Stil-Vorlage. Orte nicht geändert (Wetplate wirkte dort schon).
- Belege: `Bilder/Data/t2i/2026-12-10/stiltest_*`, `Bilder/Data/requisiten/2026-12-10/stiltest_*`, `Bilder/Data/requisiten/2026-12-10/stilvorlage_*` (gitignoriert).

### 2026-12-10 – Modell- und LoRA-Wahl (Text zu Bild, Requisit, Ort) – erster echter Lauf
- System: CachyOS
- Setup: Studio-API `/api/generate` (wie die Seiten „Text zu Bild“, „Requisit erzeugen“, „Ort erzeugen“), Format 16:9, Seed 424242, je 1 Bild. Prompt „a lighthouse on a cliff at dusk, dramatic clouds“ plus Stil bzw. Trigger; NoobAI-XL mit Tag-Liste. Workflows und LoRAs (Stärke 1,0, sofern nicht anders angegeben): (1) `flux2_9b.text_to_image` (fest RealSkin+HighDetail 0,7), (2) `flux2_9b.lora_t2i.0` + Dever Arcane, (3) `flux2.text_to_image`, (4) `flux2.lora_t2i.0` + Limbicnation Pixel Art, (5) `krea2.lora_t2i.0` ohne LoRA, (6) dito + airy anime watercolor, (7) `sdxl.noobai.t2i.1` ohne LoRA, (8) dito + Illustrious flat color v2, (9) Requisit (Modul `props`) Messinglaterne mit `flux2_9b.lora_t2i.0` + Arcane, (10) Ort (Modul `locations`) U-Bahnsteig mit `krea2.lora_t2i.0` + aged wetplate monochrome, (11) `flux2_9b.lora_t2i.0` + HighDetail 0,7 (nach der Korrektur unten).
- Ergebnis: brauchbar – alle 11 Aufträge ohne Fehler, Bilder in den richtigen Projektordnern (`t2i`, `requisiten`, `orte`), Protokoll mit LoRA, Stärke und Quelle „user“. Sichtprüfung: Pixel Art (4), Aquarell (6), Flat Color (8) und Wetplate (10) wirken deutlich; Arcane (2) nur mäßig (malerischer, kleine Figuren hinzugefügt); beim Requisit (9) wirkt Arcane **nicht** sichtbar (neutrale Produktaufnahme, Riss im Glas da), vermutlich überstimmt die Requisit-Vorlage den Stil. Klein 4B (3) zeigte zwei Leuchttürme. Ort (10) hat verzerrte Schrift auf dem Schild („NODBELY“, bekannte Schwäche der Orte).
- Befund: Im Klein-9B-LoRA-Workflow steht HighDetail mit Stärke **0** (unwirksam, nur Anker für den LoRA-Slot), nicht „fest eingebaut“. Die LoRA-Auswahl blendete sie trotzdem als „fest“ aus. Korrigiert: `fixed_loras` zählt LoRAs mit Stärke 0 nicht mehr als fest; HighDetail ist dort jetzt wählbar (Lauf 11: wirkt, Bild fast gleich dem Standard-Workflow 1).
- Laufzeit / VRAM: (1) 64 s inkl. Modellladen, (2) 32 s, (3) 16 s, (4) 6 s, (5) 44 s (1536×864), (6) 38 s, (7) 20 s, (8) 14 s, (9) 22 s, (10) 46 s, (11) 24 s; RTX 3060 Ti, kein OOM. VRAM nicht gemessen.
- Empfehlung: Text zu Bild mit allen vier Modellen einsetzbar; Krea 2 und NoobAI-XL bleiben als experimentell markiert. Für Requisiten mit Stil-LoRA den Stil-Trigger stärker gewichten bzw. Vorlage prüfen (offen). Windows: Lauf dort weiter offen.
- Belege: `Bilder/Data/{t2i,requisiten,orte}/2026-12-10/lorawahl_*` (gitignoriert).

### 2026-12-09 – LTX-2.3 IC-LoRA Deblur 0.9 – Studio-Workflow `ltx.deblur.1` (Nachtrag)
- System: CachyOS
- Setup: gleiche LoRA und Einstellungen wie im Test darunter, jetzt als Workflow `workflows/ltx/ltx_deblur_1.json` (Manifest `ltx.deblur.1`, Engine `ltx`, `source_video`, `source_fit`). Größe und Länge werden aus dem Quellclip berechnet (Seiten durch 32 teilbar, höchstens 768×448 bzw. hochkant, Bilder 8k+1, höchstens 97); nur 24-Bilder/s-Clips, andere werden mit Klartext abgelehnt. Die Seite Video hat den Abschnitt „Unscharfen Clip schärfen“.
- Ergebnis: Lauf über Studio-API mit dem Studio-Clip `studio_test_bogen_v01` (nicht unscharf, nur Funktionsprüfung): 87 s, Ausgabe 768×448, 49 Bilder, 24/s, Ton neu erzeugt; Vorschaubild, Clip und Protokoll (Quelle mit SHA-256) im Ergebnisordner. Qualität nicht neu bewertet; es gelten die Werte des Tests darunter.
- Empfehlung: nur für unscharfe 24-fps-Clips; nicht auf 48-fps-Nachbearbeitung anwenden (Reihenfolge: erst schärfen, dann nachbearbeiten).
- Belege: `Bilder/Data/video/2026-12-09/studio_test_deblur_v01.*` (gitignoriert), Tests `tests/unit/test_deblur.py`.

### 2026-12-09 – LTX-2.3 IC-LoRA Deblur 0.9 (distilled 1.1 int8) – unscharfen Clip schärfen
- System: CachyOS
- Setup: `ltx-2.3-22b-ic-lora-deblur-0.9.safetensors` (906071437 B, SHA-256 dcdd73b5…b4ab lokal berechnet; gegen Hugging Face nicht prüfbar, gesperrtes Repo; Datei vom Benutzer abgelegt, weil der lokale Token 401 lieferte), Stärke 1,0, Guide-Stärke 1,0, `latent_downscale_factor` aus dem Loader, 8 Schritte, CFG 1, euler_ancestral_cfg_pp, 768×448, 73 Bilder, 24/s, `--lowvram`. Eingang: Ingredients-Clip `ing_landscape_3_v01` mit ffmpeg `gblur=sigma=4` (Defokus-Ersatz, nur ein Unschärfegrad). Aufbau nach dem Lightricks-Beispiel V2V (kein Deblur-Beispiel im Paket), Skript `scripts/ltx_deblur_test.py`; Prompt beschreibt die Szene („sharp focus, crisp detail“). Seeds 1–3.
- Ergebnis: brauchbar – Motiv, Bildaufbau und Bewegung bleiben, Schärfe kommt deutlich zurück; Details werden erfunden. Kein Studio-Workflow gebaut.
- Messwerte: Laplace-Varianz (Median über 7 Bilder) Original 39,2, unscharf 5,0, Deblur 16,3 / 13,9 / 15,9 (also ca. 40 % der Originalschärfe). Gesichtsähnlichkeit (InsightFace, gleiches Bild gegen Original): unscharf 0,80–0,87, Deblur Seed 1 Median 0,89, Seed 2 0,886, Seed 3 0,881 (leichter Gewinn gegenüber dem unscharfen Clip, nicht gegenüber dem Original).
- Stärken / Schwächen: Haare, Tattoo-Motiv, Hintergrund wirken wieder scharf. Individuelle Merkmale gehen nicht zurück (Nasenring und Leberfleck des Originals fehlen in allen drei Seeds, Gesicht glatter, Haut etwas plastisch); Deblur „erfindet“ Details, ersetzt keine Originalschärfe. Nur ein Clip, ein Unschärfegrad, kein echter optischer Defokus, Bewegungsunschärfe nicht getestet, Lizenz (LTX-2 Community License) nicht gelesen.
- Laufzeit / VRAM: je 69 s (Seeds 2/3 warm, 73 Bilder, Seed 1 ähnlich), VRAM-Spitze 7584 MiB, RAM frei nie unter 13,9 GB (`ramwatch` nicht ausgelöst). Hinweis: `scripts/linux/stop.sh` ist ein Platzhalter, ComfyUI lief für alle drei Seeds in einem Prozess (kein Neustart je Lauf); danach von Hand beendet.
- Empfehlung: für unscharfe Clips (Defokus) mit bekannten Grenzen einsetzbar; nicht als Ersatz für Gesichtsgenauigkeit. Studio-Workflow erst bei Bedarf (Eingabe: bestehender Clip wie bei „Clip nachbearbeiten“).
- Belege: `Bilder/Data/h3_civitai_tests/ltx_deblur_2026-12-09/` (Clips, `kontaktbogen_bild36.png`, `metrik.json`, Workflow-JSON je Seed).

### 2026-12-09 – LTX-2.3 IC-LoRA Ingredients 0.9 – Paket und Prüfung (Nachtrag)
- System: CachyOS
- Stand: Custom Node `ComfyUI-LTXVideo` (ced6bad), LoRA und Workflows `ltx.ingredients.2/3/4` waren schon seit 2026-12-07 da und getestet (siehe `docs/LTX_INGREDIENTS.md`); nichts doppelt gebaut. SHA-256 der Ingredients-LoRA (515e4e13…9559) bleibt gegen Hugging Face ungeprüft, die API verbirgt die Hashes ohne gültige Anmeldung.


## Windows (Tests ab 2026-12-08)

### 2026-12-09 – Windows: Klein 9B Standard-Workflows (`flux2_9b.*`) und fuenf neu abgelegte LoRAs
- System: Windows 11, RTX 3060 Ti (8 GB), Studio per `scripts\windows\start.ps1`, ComfyUI ueber `/api/comfy/start`; `/api/models/check`: alle `flux2_9b.*` und `sdxl.noobai.t2i.1` ok. Studio-API `/api/generate`, 3:4, Seed 11, Referenz Jessy Fraser (`Data/Jessy`), je ein Lauf, Gesichtsaehnlichkeit InsightFace gegen `JESSY_portrait`. Szene wie bei den 4B-Tests (Bank im Herbstpark, Buch).
- **(a) Klein 9B Standard** (Laufzeit laut Protokoll / Aehnlichkeit): `flux2_9b.text_to_image` 99 s (erster Lauf inkl. Modellladen, Holzstuhl im Herbstlaub sauber) / -; `multiref.1` (Ganzkoerper) 38 s / 0,41; `multiref.2` (Portrait+Ganzkoerper) 50 s / 0,51; `multiref.3` (+Profil) 66 s / 0,53; `multiref.4` (+Mund) 82 s / 0,57; `style_pulpkhor.1` (Portrait, Autorenprompt) 34 s / 0,42 (Retro-Comic mit Papierstruktur, Tattoos und Haare erkennbar); `lora_t2i.0` mit PULPKHOR **explizit im LoRA-Slot gewaehlt** 28 s (Ritter-Comic im Heftstil, LoRA wirkt). **Hinweis:** ohne Auswahl im Slot laeuft `lora_t2i.0` ohne LoRA (Protokoll `loras: []`, der Katalog-Standard wird von der API nicht automatisch gesetzt, nur von der Oberflaeche) und liefert dann ein neutrales Bild. Sichtprobe multiref: Haare, Tattoos, Kleidung, Buch stimmen, Anatomie unauffaellig; Gesicht naeher mit mehr Referenzen. Alle ohne Fehler, ohne OOM.
- **(b) Fuenf LoRAs, je ein Lauf:**
  - `dx8152_flux2_klein9b_consistency_v2` (`flux2_9b.multiref.1`, Staerke 1,0): ok, 40 s, Aehnlichkeit 0,40 (ohne LoRA 0,41); Szene und Pose wie ohne LoRA, kein Gewinn (wie CachyOS-Befund).
  - `AddMicroDetails_Illustrious_v7` (`sdxl.noobai.t2i.1`, Trigger `addmicrodetails`, 0,8): ok, 46 s (inkl. Checkpoint laden), Anime/halbrealistischer Look, Laub und Boden detailreich, wie CachyOS.
  - `illustrious_cartoon_style_beta` (`sdxl.noobai.t2i.1`, `S-cartoon`, 1,0): ok, 16 s, flache grafische Formen, Anime-Look mit Game-Grafik-Anmutung, Effekt schwach bis maessig (wie CachyOS).
  - `illustrious_flat_color_v2` (`sdxl.noobai.t2i.1`, `flat color, no lineart`, 1,0): ok, 16 s, flaechige Farben ohne Konturen, Figur klein im Bild (wie CachyOS).
  - `qie2511_anylight` (Qwen Edit 2511): **technisch ok, fachlich nicht testbar.** Im Studio gibt es keinen LoRA-Slot in `qwen.*` und die LoRA ist im Katalog `selectable: false` (braucht Material-Preview-Bild und Blender-Rendering). Technischer Lauf ausserhalb des Studio-Slots: Kopie von `qwen.multiref.1` (Kopie unter dem Scratchpad, Repo unveraendert) mit zusaetzlichem `LoraLoaderModelOnly` nach der Lightning-LoRA, Portrait als Eingabe, Prompt "Relight ... warm golden sunset light from the left". Ergebnis: laeuft ohne Fehler, 144 s, warmes seitliches Licht und Schatten an der Wand, Gesicht 0,71, Figur unveraendert. Ob die LoRA fuer ihren eigentlichen Zweck (Render-basierte Neubeleuchtung) taugt, ist damit nicht belegt.
- Sichtprobe SDXL-LoRAs: Aehnlichkeit zur Referenz entfaellt (Anime, erfundene blonde Figur). Alle drei mit Warnung "Filter-Wort masterpiece" (vom Prompt-Muster, harmlos).
- Laufzeit/Fehler: 13 Laeufe, keine Fehler, kein OOM, ComfyUI-Log ohne Fehler, Queue danach leer.
- Empfehlung: Klein-9B-Standardworkflows unter Windows freigegeben; die vier selektierbaren LoRAs funktionieren wie unter CachyOS; AnyLight bleibt zurueckgestellt.
- Belege: `Data/wintest_klein9b/2026-12-09/` (lokal, nicht im Repo), AnyLight `Data/wintest_klein9b/anylight/`.

### 2026-12-09 – Windows: NoobAI-XL v1.1 (`sdxl.noobai.t2i.1`, Engine `sdxl`)
- System: Windows 11, RTX 3060 Ti (8 GB), Studio per `scripts\windows\start.ps1`, ComfyUI ueber `/api/comfy/start`; `/api/models/check`: `sdxl.noobai.t2i.1` ok (nichts fehlt). Checkpoint `NoobAI-XL-v1.1.safetensors` (SHA-256 beim Laden geprueft).
- Setup: `scripts/sdxl_test.py` (Danbooru-Tag-Prompts mit Qualitaets-Tags, 3:4), 3 Prompts (anime_park, comic_action, portrait_flat) x Seeds 11 und 22 = 6 Bilder.
- Ergebnis: **ok.** 6/6 ohne Fehler, ohne OOM (ComfyUI-Log ohne OOM), Queue danach leer.
- Laufzeit: erstes Bild 42 s (inkl. Laden des 7-GB-Checkpoints), danach 14 s je Bild (CachyOS: 10 s).
- Sichtprobe: Anime-Parkbank mit Buch und Herbstlaub sauber (blonde Haare, schwarzes/graues Shirt, Cargohose, Stiefel); Comic mit Speedlines/Rasterpunkten stimmt, Pseudo-Schrift im Bild ("SOLD", "KINGHICH") wie unter CachyOS; Portrait flat: Seed 11 zu nah am Gesicht (Auge im Anschnitt), Seed 22 gut. Hände nicht gezielt geprueft.
- Empfehlung: unter Windows freigegeben wie unter CachyOS.
- Belege: `Data/wintest_sdxl/2026-12-09/` (kontaktbogen.png, results.json, _store/).

### 2026-12-09 – Windows: Pose-Map (`pose.extract.1`), H3 Pose-Transfer, Klein 9B und Klein Base 9B Pose-Referenz
- System: Windows 11, RTX 3060 Ti (8 GB), Studio per `scripts\windows\start.ps1`, ComfyUI ueber `/api/comfy/start` (Standardstart). **Neu eingerichtet (Freigabe des Benutzers):** Custom Node `comfyui_controlnet_aux` (Quelle `github.com/Fannovel16/comfyui_controlnet_aux`, Commit c2655d2, Apache-2.0; Adresse per `git ls-remote` geprueft, HEAD = c2655d2) in `ComfyUI\custom_nodes\`; neun kleine Pakete in `ComfyUIenv` mit Constraint-Datei (scikit-image, matplotlib, omegaconf, addict, yacs, trimesh, scikit-learn, python-dateutil, rtree plus deren Abhaengigkeiten; `pip freeze` vorher/nachher: nur Ergaenzungen, **Torch 2.11.0+cu128, NumPy 2.5.4, OpenCV 5.1.0.95 unveraendert**; Stand vorher/nachher in `pose_pip_freeze_*_2026-12-09.txt` neben der ComfyUI-Installation, Constraints in `pose_constraints.txt`); DWPose-TorchScript `yolox_l.torchscript.pt` (217697649 Byte) und `dw-ll_ucoco_384_bs5.torchscript.pt` (135059124 Byte) nach `custom_nodes\comfyui_controlnet_aux\ckpts\hr16\...`, **SHA-256 stimmt mit dem Katalog ueberein**. onnxruntime/mediapipe nicht installiert (nicht noetig, `DWPreprocessor` laedt). LoRAs `minimax-h3-image_pose-transfer_v2`, `refcontrol_klein9b_pose_v2` und GGUF `flux-2-klein-base-9b-Q8_0` waren schon vorhanden.
- Setup: Engine direkt (`scripts/pose_base_test.py`, `scripts/pose_transfer_test.py`, ComfyUI-Client gegen das laufende ComfyUI), 3:4, Referenz Jessy Fraser `JESSY_ganzkoerper` (`Data/Jessy`). Pose-Quellen: **stehend** = `KADE_ganzkoerper` (Arme haengend, frontal), **sitzend** = Bank-Bild aus dem Klein-4B-Windows-Test (`flux2-multiref-2`, Jessy auf Parkbank). Prompt Klein: "a woman in a sunny park, photo"; Base mit Standard 14 Schritten; H3 mit dem Prompt aus `pose_transfer_test.py` (Bild 1 = Pose-Foto, Bild 2 = Figur). Gesichtsaehnlichkeit InsightFace gegen die Referenz. Belege lokal: `Data/wintest_pose/2026-12-09/` (maps/, flux_dist/, flux_base/, h3/, Kontaktboegen).
- Ergebnis (Laufzeit je Bild / Aehnlichkeit):
  - `pose.extract.1`: 3 Fotos je ca. 4 s, ohne Fehler; Skelett (Koerper, Schultern, Arme, Beine) korrekt, auch bei der sitzenden Pose (Beine zur Seite, Arme angewinkelt).
  - `flux2_9b.pose_ref.2` (distilled, 4 Schritte): stehend 116 s (erster Lauf inkl. Modellladen) / 54 s, 0,61 / 0,60; sitzend 54 s / 56 s, 0,49 / 0,53 (Seeds 1/2).
  - `flux2_9b_base.pose_ref.2` (Base Q8, 14 Schritte): stehend 300 s / 0,37; sitzend 290 s / 0,47 (nur Seed 1).
  - `h3image.pose_transfer.1`: stehend 276 s (inkl. Modellladen) / 0,63; sitzend 132 s / 0,41 (nur Seed 1).
  - Alle Laeufe ohne Fehler, ohne OOM, Queue danach leer.
- Qualitaet (Sichtprobe): **Klein 9B distilled folgt beiden Posen**: stehend (Arme haengend, Haende teils an der Hose) und sitzend auf der Bank (Beine uebereinander), Haare, Tattoos und Kleidung stimmen, Park als Hintergrund. **Base** setzt die sitzende Pose ebenfalls um und die stehende streng (Arme haengend), Gesicht kleiner/weicher (0,37), nicht besser als distilled, 5x langsamer. **H3 Pose-Transfer: Stehpose gut, sitzende nicht** (wie unter CachyOS): die Figur steht mit einer Hand am Kopf auf weissem Studiohintergrund statt zu sitzen; der Hintergrund kommt aus der Ganzkoerper-Referenz.
- Empfehlung: unter Windows freigegeben; als Standard `flux2_9b.pose_ref.2` (distilled), Base nur bei Bedarf, H3-Pose-Transfer nur fuer Stehposen. Alle experimentell, 1-2 Seeds, 2 Posen.
- Nicht getestet: Kette ueber die Oberflaeche (Pose-Quelle im Erzeugen-Dialog), liegende Posen, Mehrpersonen.

### 2026-12-09 – Windows: H3-Video (Engine `h3image`) – Ref2Video Turbo, Basis, HD, Full, Nachbearbeitung; LTX Ingredients nicht testbar
- System: Windows 11, RTX 3060 Ti (8 GB), 64 GB RAM, Studio per `scripts\windows\start.ps1`, ComfyUI ueber `/api/comfy/start`. `/api/models/check`: alle `h3.ref2video*`, `h3.ref2video_base_a.*` und `video.post_full.1` ohne fehlende Modelle/Nodes (nichts gesucht oder geladen).
- Setup: `/api/generate`, raw_prompt (H3-Format `<Picture n>`, Jessy laeuft langsam auf Studioboden zur Kamera), Seed 11, 640x352, 22 Bilder (kuerzeste sinnvolle Laenge, 0,9 s, 24 Bilder/s), je ein Lauf. Referenzen: Jessy Fraser (portrait, ganzkoerper, profil, mund) plus Kade, Rei, Marcus, Aleksi, TV_v01 fuer 5 bzw. 9. Alle Clips in `Data/wintest_video/2026-12-09/`.
- Ergebnis (Laufzeit gesamt, ComfyUI-Zeit; alle ohne Fehler, ohne OOM, ohne Studio-Warnung):
  - `h3.ref2video.2` (Turbo, 2 Refs) 215 s (kalt, Modellladen) -> 640x352, 22 Bilder
  - `h3.ref2video.5` (5 Refs) 83 s (warm)
  - `h3.ref2video_base_a.1` (1 Ref, mit Ton) 65 s
  - `h3.ref2video_base_a.9` (9 Refs, Maximum) 108 s
  - `h3.ref2video_hd.2` (HD mit LTX-Upscale, 2 Refs) 238 s -> 1280x704, 17 Bilder (LTX schneidet auf 8k+1)
  - `h3.ref2video_hd_a.5` (HD, 5 Refs) 237 s -> 1280x704
  - `h3.ref2video_full.2` (veraltet: HD + RIFE + RTX VSR in einem Lauf) 273 s -> 2560x1408, 48 Bilder/s, 33 Bilder
  - `video.post_full.1` auf den `hd_a.5`-Clip: 11 s -> 2560x1408, 48 Bilder/s
  - `h3.ref2video_full_a.*`/`hd.3-4`/`base_a.2-8` nicht einzeln gelaufen (gleiche Bausteine wie die getesteten Vertreter).
- Grenzen der 8-GB-Karte: VRAM-Spitze in allen Laeufen ca. 7,5 GB (nvidia-smi, Karte voll belegt, ComfyUI lagert Gewichte in den RAM aus), kein OOM. Freier RAM fiel bei Basis/HD auf ca. 3 GB, bei `full.2` auf 1,0 GB (von 64 GB): die zwei 21-GB-Modelle (H3, LTX) bleiben im RAM, deshalb ist `full` im Katalog zu Recht als veraltet markiert; `video.post_full.1` als eigener Auftrag (Modelle vorher entladen) ist unkritisch. Laengere Clips (ueber 10 s) wegen der bekannten RAM-Abbrueche (siehe Eintraege vom 01.12.) nicht neu geprueft.
- Stärken / Schwächen: Sichtprobe `hd_a.5` und `base_a.9`: Jessy erkennbar (Haare, Tattoos, Kleidung stimmen), kein Punktraster auf dem Standbild; Hintergrund im HD-Bild mit leichten Wellen im Grau. Nicht beurteilt: Bewegung ueber den ganzen Clip, Ton, mehrere Seeds.
- LTX 2.3 Ingredients (`ltx.ingredients.2/3/4`): **nicht testbar, wartet auf Freigabe**. Vorhanden: `diffusion_models/LTX2.3/ltx-2.3-22b-distilled-1.1_transformer_only_int8_convrot.safetensors` (21,5 GB), Gemma 3 fp8, Text-Projection, Video- und Audio-VAE (`/api/models/check` meldet sie als vorhanden). Fehlt: (1) LoRA `ltx-2.3-22b-ic-lora-ingredients-0.9.safetensors` (1 308 778 338 Byte, bei Hugging Face gesperrt, Zustimmung nur durch den Benutzer) nach `ComfyUI/models/loras/`; (2) Custom Node `ComfyUI-LTXVideo` (Commit ced6bad) in `ComfyUI/custom_nodes/` (Knoten `LTXAddVideoICLoRAGuide`, `LTXICLoRALoaderModelOnly` fehlen in `/object_info`); (3) Pakete in `ComfyUI/venv` (alle nicht installiert): `colour-science`, `diffusers`, `ninja`, `OpenImageIO` (Torch unveraendert lassen). Nichts installiert oder geladen.
- **Nachtrag (nach Freigabe des Benutzers im Chat):** Custom Node `ComfyUI-LTXVideo` per `git clone` + `checkout ced6bad` nach `ComfyUI/custom_nodes/` installiert; Pakete mit Constraint-Datei (Torch, torchaudio, torchvision, NumPy, OpenCV fest) installiert: `colour-science` 0.4.7, `diffusers` 0.43.0, `ninja` 1.11.1.4, `OpenImageIO` 3.2.3.0 (plus Zusatzpakete `importlib_metadata`, `lazy-importer`, `zipp`); Paketstand vorher/nachher in `D:/no0bz-reference-studio/tmp/ltxinst/freeze_*.txt`, Diff nur diese Neuzugaenge, Torch/NumPy/OpenCV unveraendert. ComfyUI startet mit dem Node ohne Importfehler (Knoten `LTXAddVideoICLoRAGuide`, `LTXICLoRALoaderModelOnly` jetzt vorhanden, 1173 Knoten). `/api/models/check`: `ltx.ingredients.2/3/4` melden nur noch die LoRA `ltx-2.3-22b-ic-lora-ingredients-0.9.safetensors` als fehlend (Pfade in `config/local.toml` kein Problem). **Nachtrag 2 (LoRA vom Benutzer abgelegt, Groesse 1308778338 Byte ok):** `/api/models/check`: `ltx.ingredients.2/3/4` ohne fehlende Modelle/Nodes, keine Pfadluecken in `config/local.toml`. Je ein Lauf ueber `/api/generate` (Seed 11, 768x448, 49 Bilder = 2 s, Jessy Fraser: portrait, profil, ganzkoerper, mund; Szene "dim rehearsal room", Figurenbeschreibung in CHARACTER): `ltx.ingredients.2` 294 s (kalt), `.3` 284 s, `.4` 276 s; alle ok, 768x448, 49 Bilder mit Ton, keine Warnung, kein OOM. VRAM-Spitze 7,6-7,8 GB, freier RAM minimal 11-13 GB (deutlich weniger Druck als H3-HD). Zeiten hoeher als unter CachyOS (85-160 s, dort `--lowvram`; hier Standardstart mit Auslagerung). Sichtprobe `ingredients.2`: Jessy gut erkennbar (Haare, Lippenstift, Brust-Tattoo, Shirt), Probenraum mit Lampen und Personen im Hintergrund entsteht, Ortsangabe wirkt. Nicht gemessen: Gesichtsaehnlichkeit, mehrere Seeds, Bewegung. Empfehlung: `ltx.ingredients.2/3/4` unter Windows freigegeben.
- Empfehlung: H3-Video-Workflows (Turbo, Basis, HD, Nachbearbeitung) unter Windows freigegeben, Zeiten wie unter CachyOS; `full` bleibt veraltet. LTX Ingredients erst nach Freigabe von Node, Paketen und LoRA.

### 2026-12-09 – Windows: SeedVR2 3B Upscale 2x (`seedvr2.upscale.1`) plus RIFE und NVIDIA RTX Video Super Resolution
- System: Windows 11, RTX 3060 Ti (8 GB), Studio per `scripts\windows\start.ps1`, ComfyUI ueber `/api/comfy/start` (Standardstart, Torch 2.11.0+cu128, ComfyUI-Meldung "PyTorch CUDA version below 13.0"). `/api/models/check`: `seedvr2.upscale.1` und `video.post_full.1` ohne fehlende Modelle/Nodes (Custom Nodes `comfyui-frame-interpolation` und `comfyui_nvidia_rtx_nodes` geladen; nichts gesucht oder geladen).
- Setup: SeedVR2 ueber `/api/generate` (raw_prompt, Seed 11, `workflow_id` `seedvr2.upscale.1`), Eingabe Jessy Fraser `JESSY_portrait`: (A) auf 960x1286 verkleinerte Kopie (typische Paketbild-Groesse) und (B) das Original 1792x2400. RIFE und VSR direkt ueber `scripts/video_post_test.py` (ComfyUI-API, kein Studio-Workflow `video.post_full.1`, weil kein Ergebnis-Clip im Studio vorhanden war) mit `Data/_papierkorb/charakter_Jessy-Fraser/2026-12-02/clip_v01.mp4` (1152x640, 24 fps, 56 Bilder, 2,3 s) als Quelle: RIFE rife49 x2, VSR x2 ULTRA, je einzeln.
- Ergebnis: **ok, ohne Fehler und ohne Speicherfehler (OOM).**
  - (A) 960x1286 -> **1920x2572**, 33 s Laufzeit in ComfyUI (40 s gesamt, inkl. Modellladen; Modell-Init im Sampler 15 s).
  - (B) 1792x2400 -> **3584x4800** (17 MP), 61 s ComfyUI-Zeit (63 s gesamt, warm; Sampler-Init 25 s). Kein Abbruch trotz 8 GB (getiltes Kodieren/Dekodieren, dynamisches Offloading).
  - RIFE x2: 56 -> 111 Bilder, 24 -> 48 fps, 5,9 s. VSR x2: 1152x640 -> 2304x1280, 5,5 s. Beide ohne Fehler.
  - ComfyUI-Protokoll: keine Fehler/OOM; Warnung nur zur Torch-CUDA-Version (cu128, empfohlen cu130).
- Stärken / Schwächen: Sichtprobe (Gesichtsausschnitt, Lanczos-Vergroesserung gegen SeedVR2): Haare, Wimpern, Piercings, Tattoos und Lippenkontur deutlich schaerfer, Identitaet und Farben erhalten (Farbangleichung `lab`). **Schwaeche:** Haut wird stark geglaettet, Poren/Hautstruktur der Vorlage verschwinden, das Gesicht wirkt "geschminkt-glatt"/leicht plastisch (bei 960 px staerker als bei 1792 px). Fuer Referenzbilder ist das akzeptabel, fuer Foto-Optik nicht ideal. Video: VSR-Standbild sauber (Wand, Haare, Kleidung), Haar-Bewegungsunschaerfe stammt aus der Quelle; RIFE nicht auf Ruckler/Geisterbilder untersucht (nur Lauf, Bildzahl, fps belegt).
- Laufzeit / VRAM: SeedVR2 33-61 s je Bild auf 8 GB, VRAM-Spitze nicht gemessen. RIFE/VSR je ca. 6 s fuer 2,3 s Clip. Nicht getestet: Studio-Knopf "Hochskalieren" im Charakter-Editor, `video.post_full.1` als Studio-Workflow, laengere Clips, mehrere Seeds.
- Empfehlung: `seedvr2.upscale.1`, RIFE und RTX VSR unter Windows freigegeben (Zeiten wie unter CachyOS, keine Windows-Besonderheit). Bei Foto-Referenzen die Hautglaettung beachten.
- Belege: `Data/wintest_seedvr2/` (`eingang/`, `2026-12-09/`, `video/`; lokal, nicht im Repo).

### 2026-12-09 – Windows: Krea 2 (Engine `krea2`) – alle 6 Studio-Workflows je einmal
- System: Windows 11, RTX 3060 Ti (8 GB), Studio per `scripts\windows\start.ps1`, ComfyUI ueber `/api/comfy/start`. `/api/models/check`: alle 6 Workflows ohne fehlende Modelle/Nodes (Custom Node `comfyui-krea2edit` vorhanden; nichts gesucht oder geladen).
- Setup: `/api/generate` (Identity/Slider/LoRA) bzw. Charakter-Editor-API (Jugend), `raw_prompt`, Seed 11, 3:4, hd erzwungen. Identity-Workflows: Bild 1 (Szene) = `KADE_ganzkoerper`, Bild 2 (Person) = `JESSY_portrait` (Swap Kade -> Jessy), Anweisung "Replace the person with this person. Keep pose, framing and background."; Slider STRENGTH 2. Gesichtsaehnlichkeit InsightFace gegen `JESSY_portrait`. Je ein Lauf, `identity_edit` kalt (Modellladen).
- Ergebnis (Laufzeit gesamt / Aehnlichkeit):
  - `krea2.identity_edit.2` 243 s (kalt) / 0,89 (Gesicht 382 px)
  - `krea2.identity_slider.2` (STRENGTH 2) 183 s / 0,89 (380 px)
  - `krea2.weight_slider.0` (STRENGTH 3, erwachsene Frau, Ganzkoerper) 58 s / - (kein Referenzgesicht; im Bild ist der Kopf oben abgeschnitten, kein Gesicht erkannt)
  - `krea2.lora_t2i.0` (Standard-LoRA airy anime watercolor, ohne Trigger im Prompt) 53 s / - (Kontrollwert 0,13 gegen Jessy, erwartbar, andere Frau; Fotostil statt Aquarell, da Trigger fehlte)
  - `krea2.youth_t2i.0` (Maedchen 12, Illustration) 215 s fuer 4 Bilder (ca. 54 s je Bild)
  - `krea2.youth_photo_t2i.0` (Maedchen 12, Foto-Stil) 195 s fuer 4 Bilder (ca. 49 s je Bild)
  - Alle 6 ohne Fehler, ohne Speicherfehler (OOM), ohne Warnungen in der Studio-Meldung.
- Stärken / Schwächen: Sichtprobe. Identity: wie unter CachyOS **schneidet Krea auf Portrait zu** (Ergebnis ist Jessy als Portrait, Kades Ganzkoerper-Szene geht verloren); Identitaet sehr gut (Haare, Tattoos Brust/Hals, Piercings uebernommen). Slider +2 liefert praktisch dasselbe Bild wie ohne Slider. Weight-Slider: Koerper kraeftiger, aber Kopf abgeschnitten (Prompt "full body" im 3:4-Ausschnitt; Prompt/Format anpassen). Jugend-Illustration (Aquarell-Bilderbuch) und Jugend-Foto (Zoepfe, Brille, Kleidung stimmen, Anatomie unauffaellig) sauber. Hinweise: `youth_*` laufen nur ueber den Charakter-Editor (Modul `character_youth`), `/api/generate` lehnt sie ab; der Editor blockiert Begriffe wie "photo" im Namen.
- Empfehlung: `krea2.*` unter Windows freigegeben (Zeiten wie unter CachyOS: 8 GB reichen, kein Eingriff noetig). Nicht getestet: Slider-Werte ausser 2/3, Stil-LoRA mit Trigger, mehrere Seeds. Test-Entwuerfe "TEST Win Krea2" und "TEST Win Krea2 B" liegen im Editor (`Data/charakter_entwurf_d03c7c796a`, `..._06e870b0a9`).
- Belege: `Data/wintest_krea2/2026-12-09/` (lokal, nicht im Repo).

### 2026-12-09 – Windows: MiniMax H3 Image (Engine `h3image`) – Bild-Workflows, Charakterbogen, Referenzgrenze
- System: Windows 11, RTX 3060 Ti (8 GB), Studio per `scripts\windows\start.ps1`, ComfyUI ueber `/api/comfy/start` (Standardstart, kein `--lowvram`-Neustart zwischen den Laeufen). `/api/models/check`: alle getesteten Workflows ohne fehlende Modelle/Nodes (nichts gesucht oder geladen); `h3image.pose_transfer.1` meldet fehlend: LoRA `minimax-h3-image_pose-transfer_v2`, `dw-ll_ucoco_384_bs5.torchscript.pt`, `yolox_l.torchscript.pt`; in `custom_nodes` fehlt ausserdem `comfyui_controlnet_aux` (nicht installiert, nicht gesucht).
- Setup: `/api/generate`, `raw_prompt`, Seed 11, hd erzwungen. Referenzen Jessy Fraser (`Data/Jessy`: portrait, ganzkoerper, profil, mund); fuer 5-9 Referenzen zusaetzlich Kade, Rei, Marcus, Aleksi (je Ganzkoerper) und Requisit TV_v01 aus `Data`. Szene: Jessy auf Parkbank im Herbst (ab 5 Refs mit weiteren Personen/TV). 1-4 Refs in 3:4, 5-9 in 16:9 (1536x864). Gesichtsaehnlichkeit InsightFace gegen `JESSY_portrait`. Je ein Lauf, `multiref.1` kalt (Modellladen ca. 160 s), danach warm.
- Ergebnis (Laufzeit gesamt / Aehnlichkeit fuer Jessy / Gesichtsgroesse):
  - `h3image.multiref.1` (Ganzkoerper) 217 s (kalt) / 0,32 / 182 px
  - `h3image.multiref.2` (Portrait + Ganzkoerper) 120 s / 0,59 / 216 px
  - `h3image.multiref.4` (Portrait, Ganzkoerper, Profil, Mund) 300 s / 0,53 / 225 px
  - `h3image.multiref.6` (4x Jessy + Kade + TV, 16:9) 380 s / 0,28 / 97 px (Gesichter unter 110 px, Metrik unzuverlaessig)
  - `h3image.multiref.9` (4x Jessy, Kade, TV, Rei, Marcus, Aleksi) **1400 s** / 0,28 / 95 px
  - `h3image.w4a8.5` (5 Refs, 6 Schritte) 340 s / 0,44 / 97 px
  - `h3image.w4a8fast.5` (Fast-LoRA, 2 Schritte) 330 s / 0,37 / 95 px
  - `h3image.w4a8.8` (8 Refs) **1621 s** / 0,31 / 98 px
  - `h3image.charswap.2` (Bild 1 Kade-Ganzkoerper = Szene, Bild 2 Jessy-Portrait) 150 s / 0,63 / 151 px
  - `h3.charsheet.1` (Jessy-Ganzkoerper, 3072x1536, 10 Schritte) 630 s / 0,67 und 0,62 (Vorder- und Dreiviertelansicht)
  - `h3.charsheet_closeups.2` (Foto + fertiger Bogen, 3072x768, 10 Schritte) 894 s / 0,43 (372 px)
  - `h3image.pose_transfer.1`: **nicht testbar** (siehe System).
  - Alle 11 gelaufenen Workflows ohne Fehler und ohne Speicherfehler (OOM); in der Studio-Meldung keine Warnungen.
- Stärken / Schwächen: Sichtprobe: `multiref.6` und `.9` setzen alle Referenzen um (9 Refs: Jessy, Rei, Kade, Marcus, Aleksi sitzen/stehen auf und hinter der Bank, TV daneben, Outfits/Tattoos/Haarfarben stimmen), die Personen sind aber klein und steif frontal angeordnet; `w4a8.5`, `w4a8fast.5` und `w4a8.8` zeigen alle Personen (Jessy, Kade, Rei bzw. zusaetzlich Marcus) und den TV, ebenfalls klein und frontal; Fast-LoRA bringt unter Windows keinen Zeitgewinn (330 gegen 340 s). `charswap.2` hat Jessy in der Pose von Kade auf weissem Hintergrund erzeugt: Figur getauscht, Kleidung und Tattoos von Jessy uebernommen. Charakterbogen gut: vier Ansichten (vorn, Dreiviertel, Seite, hinten) konsistent in Haar, Tattoos, Kleidung, Stiefeln. Close-ups: Bildausschnitt zu tief (Gesicht endet an der Nase, Fokus auf Brust-Tattoo und Haar), mit meinem Prompt keine echten Gesichts-Nahaufnahmen; Prompt-Format fuer Close-ups muss "face" und Kopfausschnitt ausdruecklich nennen (nicht weiter untersucht).
- Referenzgrenze auf 8 GB: **keine harte Grenze erreicht**. 1-6 Referenzen laufen in 2-6,5 min; 8 und 9 Referenzen laufen ebenfalls (27 bzw. 23 min), aber fuer den Alltag unbrauchbar langsam (Auslagerung in den RAM). Anders als unter CachyOS (5 Referenzen mit int8 und w4a8 Speicherfehler im Conditioning, 8 Referenzen Fehler) gab es unter Windows 11 in keinem Lauf einen Fehler; Ursache ungeklaert (ComfyUI-Version, Windows-Speicherverwaltung/Auslagerung). Pragmatische Grenze: bis 4 Referenzen zuegig (unter 5 min), 5-6 brauchbar (ca. 6 min), 8-9 nur im Ausnahmefall.
- Empfehlung: `h3image.multiref.1-6`, `charswap.2`, `w4a8.5`, `w4a8fast.5` und `h3.charsheet.1` unter Windows freigegeben; `multiref.9`/`w4a8.8` laufen, sind aber sehr langsam. `h3.charsheet_closeups.2` laeuft, Prompt fuer echte Gesichts-Nahaufnahmen noch abzustimmen. `h3image.pose_transfer.1` bleibt ungetestet (LoRA, Pose-Modelle und Node `comfyui_controlnet_aux` fehlen). Nicht getestet: `multiref.3`, `.5`, `.7`, `.8` (nicht verlangt). Ein Lauf je Workflow, Seed 11.
- Belege: `Data/wintest_h3/2026-12-08/` und `Data/wintest_h3/2026-12-09/` (lokal, nicht im Repo).

### 2026-12-08 – Windows: Qwen Image Edit 2511 (Engine `qwen`) und Qwen Image 2.1 (`qwen21`) – alle Studio-Workflows je einmal
- System: Windows 11, RTX 3060 Ti (8 GB), Studio per `scripts\windows\start.ps1`, ComfyUI ueber `/api/comfy/start`. `/api/models/check`: alle 9 Workflows ohne fehlende Modelle/Nodes (nichts gesucht oder geladen).
- Setup: `/api/generate`, 3:4, Seed 11, Referenz Jessy Fraser (`Data/Jessy`). Szene wie bei Klein 4B (Bank im Herbstpark, Buch). Edit-Workflows: keep_size.2 Bild 1 = Ergebnis von `flux2.multiref.2`, Bild 2 = Portrait, "Replace the face ..." (raw_prompt); camera_angle `<sks> left side view eye-level shot medium shot`; segment_swap Bild 1 = Bank-Szene, Bild 2 = Requisit TV_v01, SEGMENT "book"; qwen21.edit_lora.1 "Turn this picture into a watercolor painting"; edit_lora.2 Szene wie oben, Standard-LoRA Consistency 1,0 (Pflichtfeld, sonst Fehlermeldung des Studios); person_swap.2 Bild 1 = Bank-Szene, Bild 2 = Portrait (dieselbe Person, siehe unten). Gesichtsaehnlichkeit InsightFace gegen `JESSY_portrait` (bestes Gesicht). Je ein Lauf.
- Ergebnis (Laufzeit gesamt / Aehnlichkeit): `qwen.multiref.1` 141 s (erster Lauf inkl. Modellladen) / 0,51; `qwen.multiref.2` 66 s / 0,83; `qwen.multiref.3` 84 s / 0,66; `qwen.edit.keep_size.2` 69 s / 0,66; `qwen.camera_angle` 63 s / 0,49 (reines Profil, erwartbar niedrig); `qwen.segment_swap` 87 s / 0,59 (Buch durch TV ersetzt, Rest unveraendert); `qwen21.edit_lora.1` 153 s / 0,61 (Aquarell, Pose und Outfit erhalten); `qwen21.edit_lora.2` 165 s / 0,80; `qwen21.person_swap.2` 321 s / 0,63. Alle 9 ohne Fehler im Lauf, keine ComfyUI-Fehler, kein Speicherproblem.
- Stärken / Schwächen: Sichtprobe: Haare, Tattoos, Kleidung stimmen ueberall. Auffaelligkeiten: `qwen21.edit_lora.2` mit zwei Bildern derselben Person (Portrait + Ganzkoerper) zeigt **zwei Frauen** im Bild (Person doppelt, wie schon bei Qwen mit mehreren Referenzen bekannt) – der Wert 0,80 taeuscht dann; fuer diesen Workflow Bild 1 = Person, Bild 2 = Outfit/Szene nutzen. `person_swap.2` mit identischer Person ist kein aussagekraeftiger Test des Tauschs (nur Lauf/Laufzeit belegt), 321 s ist der langsamste Workflow. `qwen.multiref.1` mit Ganzkoerper-Referenz hat wie bei Klein das kleinste Gesicht (0,51).
- Empfehlung: `qwen.*` und `qwen21.*` unter Windows freigegeben (Verhalten und Zeiten wie unter CachyOS). Person-Swap mit zwei verschiedenen Personen waere der naechste Test (Windows hat nur Jessy als Referenz).
- Belege: `Data/wintest_qwen/2026-12-08/` (lokal, nicht im Repo).

### 2026-12-08 – Windows: FLUX.2 Klein 4B (Engine `flux2`) – alle Studio-Workflows je einmal
- System: Windows 11, RTX 3060 Ti (8 GB), Studio per `scripts\windows\start.ps1`, ComfyUI ueber den Studio-Knopf/API (`/api/comfy/start`), Modell `flux-2-klein-4b-fp8.safetensors`. Alle Workflows laut `/api/models/check` ohne fehlende Modelle.
- Setup: Studio-API `/api/generate`, 3:4 (768x1024), Seed 11, Referenz Jessy Fraser (`Data/Jessy`: portrait, ganzkoerper, profil, mund). Szene (multiref): "The woman sits on a wooden bench in an autumn park and reads a book. Keep her face, hair, tattoos and clothing." Gesichtsaehnlichkeit InsightFace gegen `JESSY_portrait`. Je ein Lauf, warm (ComfyUI war nach Start geladen).
- Ergebnis (Laufzeit gesamt / Aehnlichkeit): `flux2.text_to_image` 53 s (inkl. Laden, Stuhl sauber) / -; `flux2.multiref.1` (nur Ganzkoerper) 23 s / 0,40; `flux2.multiref.2` (Portrait + Ganzkoerper) 23 s / 0,60; `flux2.multiref.3` (+Profil) 29 s / 0,51; `flux2.multiref.4` (+Mund) 38 s / 0,54; `flux2.lora_t2i.0` (Standard-LoRA Limbicnation Pixel-Art) 8 s, Pixelart-Ritter, LoRA wirkt; `flux2.refine` (Portrait als REF1, 768x1024 -> 1248x1680) 71 s / 0,94 (Identitaet erhalten). Alle 7 ohne Fehler und Warnungen, Bilder sichtgeprueft: Tattoos, Haare, Kleidung stimmen, Anatomie unauffaellig.
- Stärken / Schwächen: Windows verhaelt sich wie unter CachyOS (Referenz 2026-12-06: multiref.2 27 s / 0,47). multiref.1 mit Ganzkoerper-Referenz hat die kleinste Aehnlichkeit (kleines Gesicht); Portrait als Referenz hilft. Nur 1 Seed je Workflow, Werte streuen (siehe Testmatrix).
- Empfehlung: `flux2.*` unter Windows freigegeben (multiref.4 und lora_t2i.0 sind damit erstmals gelaufen, bleiben als experimentell markiert).
- Belege: `Data/wintest_flux2/2026-12-08/` (lokal, nicht im Repo).

### 2026-12-09 – QC „Text“: Vision-Modell `qwen3-vl:4b` (Ollama, lokal) statt Tesseract
- System: CachyOS, RTX 3060 Ti (8 GB), lokaler Ollama 0.32.1, Modell `qwen3-vl:4b` (3,3 GB, mit Freigabe heruntergeladen), ComfyUI beendet. Testsatz: 24 Requisiten-Bilder, 18 Orte-Bilder, 30 echte Bilder (die Bilder der beiden Prompt-Tests oben).
- Setup: Bild (lange Seite 1280, JPEG) + Prompt „Is there any readable or garbled lettering on signs, shop fronts, posters, labels, screens or objects (also single letters)? Reply as JSON … Do not reason step by step; answer immediately.“, Temperatur 0, `num_ctx` 8192, `num_predict` 3000, `keep_alive` 0.
- Ergebnis: **gut, deutlich besser als Tesseract.** Requisiten A (5 Bilder mit bekanntem Buchstaben): **5/8 gemeldet, alle 5 bekannten gefunden** (Tesseract 1/8); Requisiten B+C (sauber): **0/16** Fehlalarme; Orte A+B (Schilder): **11/12** (Tesseract 1/12), Orte C (blanko): 5/6 (kleine Restschrift auf Tafeln/Plakaten, nicht einzeln geprüft); echte Bilder: 5/30 (u. a. Albumtitel im Plattenladen, Beschriftungen im Proberaum; nicht Bild für Bild verifiziert).
- Stärken / Schwächen: findet einzelne große Buchstaben, verzerrte Schilderschrift und CJK-Schrift. Qwen3-VL denkt immer (nicht abschaltbar): ohne „answer immediately“ und genug `num_predict` bei belebten Bildern leere Antwort (Token-Limit); mit ca. 1-3 s (einfache Requisitenbilder) bis 17 s (belebte Straße) je Bild bei geladenem Modell, über die Studio-API mit Neuladen des Modells (keep_alive 0) 5-31 s. Kann Text halluzinieren oder missdeuten (Hinweis, kein Urteil). Ein Lauf je Bild, Prompt nicht weiter optimiert.
- Laufzeit / VRAM: Modell ca. 4 GB VRAM: nicht gleichzeitig mit ComfyUI auf der 8-GB-Karte.
- Empfehlung: als optionale Stufe eingebaut (Einstellungen → Sprache und Erkennung → „Bildmodell für die Textprüfung“, Standard aus = Tesseract); Bilder gehen nur an den lokalen Ollama (Loopback), nie an den Text-Server aus `config/local.toml`. Zum Nutzen: `ollama serve`, ComfyUI beenden, Modell wählen.
- Belege: `Bilder/Data/props_text_test/`, `Bilder/Data/orte_text_test/` (lokal, nicht im Repo).

### 2026-12-09 – Orte-Vorlage: „no text“ wirkungslos, „blank and unprinted“ ersetzt Schrift durch weiße Platzhalter (Klein 9B)
- System: CachyOS, RTX 3060 Ti (8 GB), echtes ComfyUI (mit Freigabe gestartet und beendet), Studio-API, 16:9, Seeds 11 und 12.
- Setup: drei Orte mit typischer Beschriftung (Einkaufsstraße mit Läden und Cafés, Plattenladen, U-Bahn-Bahnsteig) × drei Prompts × 2 Seeds = 18 Bilder. **A** = bisherige Vorlage („{scene}. Empty location with nobody in it, no people, no figures, wide establishing photograph, natural light, no text.“); **B** = wie A ohne „, no text“; **C** = statt „no text“: „All signs, posters, screens and labels are blank and unprinted.“
- Ergebnis: **A und B praktisch gleich:** lesbare oder verzerrte Schrift auf Ladenschildern (z. B. „NOITONE VENET“ auf einem roten Schild), Tafeln und Plakaten bleibt; das „no text“ hat hier keinen sichtbaren Einfluss (anders als bei den Requisiten, wo es Buchstaben auslöste). **C** entfernt die Schrift auf Schildern und Bildschirmen weitgehend, ersetzt sie aber durch auffällig weiße, leere Tafeln und Bildschirme (Straße, Plattenladen, Bahnhof); eine Kreidetafel mit Gekritzel und einzelne Plakate bleiben. Plattenhüllen im Laden bleiben bunt bedruckt in A, B und C. Die QC-Prüfung „Text“ meldete bei allen 18 Bildern nichts (große Schilder mit verzerrter Schrift werden nicht als Wort erkannt).
- Stärken / Schwächen: Nur Sichtprobe, drei Orte, zwei Seeds. Die weißen Platzhalter wirken künstlich und würden bei Nutzung als Orts-Referenz mit in die Szene übernommen.
- Laufzeit / VRAM: etwa 35 s je Bild, kein OOM.
- Empfehlung: **Orte-Vorlage unverändert lassen.** Für Orte, die als Referenz dienen, Schilder und Schrift im Zweifel mit dem QC-Hinweis prüfen oder gezielt per Inpainting ersetzen; Variante C nur, wenn leere Tafeln gewünscht sind.
- Belege: `Bilder/Data/orte_text_test/` (18 Bilder, `kontaktbogen_A_B_C.png`, `ausschnitte_A_B_C.png`), lokal, nicht im Repo.

### 2026-12-09 – Requisiten-Prompt: „no text“ erzeugt Text; Gegenmittel „unprinted blank surfaces“ (Klein 9B, `flux2_9b.text_to_image`)
- System: CachyOS, RTX 3060 Ti (8 GB), echtes ComfyUI (mit Freigabe gestartet und beendet), Aufruf über die Studio-API, 1:1, Seeds 11 und 12.
- Setup: vier Gegenstände mit typischer Beschriftung (Audiokassette, CD-R in Hülle, Bierflasche, Hardcover-Buch) × drei Prompts × 2 Seeds = 24 Bilder. **A** = bisherige Vorlage des Moduls Requisiten („… product photo, no people, no hands, no text.“); **B** = positive Vorgabe („All surfaces are plain, blank and unmarked: matte unprinted material, no label, no lettering, no logo, no markings.“); **C** = „minimalist plain design with smooth unprinted blank surfaces.“ ohne Negation.
- Ergebnis: **A zeigt bei 5 von 8 Bildern Buchstaben** (großes „A“ auf Kassette ×2, Flasche ×2 inkl. Etikett mit Fantasieschrift, Buch ×1; Sichtprobe); **B 0 von 8, C 0 von 8**. B liefert strikt weiße, leere Muster (Kassette teils komplett schwarz, Buch weiß), C wirkt natürlicher (Kassette mit leerem Etikett und Streifen, Flasche ohne Etikett). Die neue QC-Prüfung „Text“ meldete bei allen 24 Bildern nichts: sie wertet nur Wörter ab 3 Buchstaben und übersieht einzelne große Buchstaben (Grenze der Prüfung, nicht des Tests).
- Stärken / Schwächen: Das Verneinen („no text“) lenkt das Modell auf Text; die positive Beschreibung „unbedruckt/blank“ wirkt zuverlässig. Zwei Seeds je Gegenstand, vier Gegenstände, nur Klein 9B; Auswirkung auf Gegenstände, die Text tragen sollen (Logo gewünscht), nicht geprüft: dafür den Text im Prompt ausdrücklich angeben. Die Vorlage des Moduls Orte enthält ebenfalls „no text“ (nicht getestet, nicht geändert).
- Laufzeit / VRAM: etwa 30 s je Bild, kein OOM.
- Empfehlung: **Variante C** als Vorlage der Requisiten übernommen (`modules/props.py`); „no people, no hands“ bleibt unverändert (Negationen dort nicht geprüft).
- Belege: `Bilder/Data/props_text_test/` (24 Bilder, `kontaktbogen_A_B_C.png`; Zeilen A, B, C; Spalten Kassette, CD, Flasche, Buch je Seed 11/12), lokal, nicht im Repo.

### 2026-12-09 – `h3.charsheet_closeups.2` – Nachtest auf CachyOS (Widerspruch zum Windows-Befund „Ausschnitte bis zur Nase“)
- System: CachyOS, RTX 3060 Ti (8 GB), echtes ComfyUI (mit Freigabe gestartet und beendet), Aufruf über die Studio-API mit dem Prompt `character_editor.build_prompt("closeups")` (der des Charakter-Editors, enthält „head and shoulders with space above the head …“), Bild 1 = `JESSY_ganzkoerper`, Bild 2 = `Jessy Fraser: Charakterbogen`, 3072x768, REFSIZE match, Seed 7.
- Ergebnis: **gut.** Alle vier Ansichten zeigen Kopf mit vollständigem Haaransatz und Schultern (nichts abgeschnitten): vorn, Dreiviertel, Profil, hinten ohne Gesicht; Piercing, Muttermale, Halstattoo, blonde Wellen mit dunklem Ansatz stimmen mit dem Bogen überein. Keine Warnungen. Gesichtsähnlichkeit nicht gemessen.
- Stärken / Schwächen: Der Windows-Befund lässt sich mit dem Studio-Prompt nicht nachstellen; die wahrscheinlichste Erklärung ist ein älterer oder kürzerer Prompt ohne die Rahmenvorgabe („space above the head, wide enough …“), das ist aber nicht belegt (Windows-Prompt und -Quellbilder nicht verglichen). Ein Lauf, ein Seed, eine Person.
- Laufzeit / VRAM: 193 s Auftragsdauer laut Protokoll (Modell bereits geladen), kein OOM.
- Empfehlung: Prompt unverändert lassen; Windows-Befund bei nächster Gelegenheit dort mit dem Editor-Prompt gegenprüfen.
- Belege: `Bilder/Data/closeup_nachtest/2026-12-09/closeups_jessy_v01.png` (+ `_halb.png`), lokal, nicht im Repo.

### 2026-12-09 – H3 Stil-Clip (`h3.style_transfer.1`) – Nachtest mit Anime-Vorlage
- System: CachyOS, RTX 3060 Ti (8 GB), echtes ComfyUI (mit Freigabe über die Oberfläche gestartet), Aufruf über den Abschnitt „Stil-Clip“ der Seite Video.
- Setup: wie im Aquarell-Test, 672x384, 73 Bilder, Vorlage `stilreferenz_anime_park_v01.png` (Anime, Herbstpark, blonde Leserin), Stichworte „cel-shaded anime, clean lines, vivid saturated colors.“, Inhalt „young woman in a green coat walking a small white dog along a path in an autumn park, camera pans“, Seed 2073779049.
- Ergebnis: **gut (Sichtprobe an 4 Bildern).** Kein Fehler, 3,04 s, 24 Bilder/s. Cel-Shading, klare Linien und kräftige Farben der Vorlage deutlich übernommen; Mantel, weißer Hund und Kamerafahrt stimmen. Der frühere Eindruck „Effekt bei Anime schwach“ gilt mit dem Studio-Workflow (Turbo + LoRA 1,0, 8 Schritte) so nicht; ein Vergleich ohne LoRA wurde nicht neu gemacht.
- Stärken / Schwächen: Die Figur übernimmt Haarfarbe und -länge der Vorlage (lang, blond), obwohl der Inhalt dazu nichts sagt: dieselbe Merkmalsübernahme wie beim Aquarell. Auch Ort und Jahreszeit der Vorlage und des Prompts fallen zusammen (Herbstpark), die Trennung von Stil und Inhalt ist hier nicht unterscheidbar. Ein Lauf, ein Seed.
- Laufzeit / VRAM: ca. 70 s (Sampling 5,6 s je Schritt, Modell warm nach dem Start), kein OOM.
- Empfehlung: einsetzen; Vorlage wählen, deren Figur der gewünschten ähnelt oder Haare/Kleidung im Inhalt ausdrücklich nennen.
- Belege: `Bilder/Data/video/2026-12-09/stil_anime_v01.mp4`, `stil_anime_kontakt_v01.png` (lokal, nicht im Repo).

### 2026-12-09 – H3 Stil-Clip als Studio-Workflow (`h3.style_transfer.1`, Style-Transfer-LoRA hinter Turbo v0.1) – Aquarell-Stilvorlage
- System: CachyOS, RTX 3060 Ti (8 GB), echtes ComfyUI 0.46.0 (ueber die Oberflaeche gestartet), Aufruf ueber den neuen Abschnitt „Stil-Clip“ der Seite Video (Engine `h3image`, Projekt `video`).
- Setup: Workflow `h3.style_transfer.1` (Variante „S_b“ der Tests vom 2026-12-06: Turbo-LoRA v0.1 1,0 + `h3_style_transfer_DS_step1080` 1,0, 8 Schritte, er_sde/beta, Trigger fest im Prompt), 672x384, Stilvorlage = Aquarell-Portrait eines alten Fischers (`stilreferenz_aquarell_fischer.png`, Krea 2), Stil-Stichworte „airy anime watercolor, soft washes, pale pastel colors.“, Inhalt „[Shot 1] A wide shot captures a young man in a red jacket walking a brown dog along a path in a sunny summer park. The camera pans to follow him.“, je ein Lauf mit 73 Bildern (3 s) und 124 Bildern (5 s), Seeds zufaellig (2059894136, 2044123136).
- Ergebnis: **gut (Sichtprobe an je 4 Bildern pro Clip).** Beide Laeufe ohne Fehler und ohne OOM; Ausgabe 672x384, 24 Bilder/s, 73 bzw. 124 Bilder, Ton vorhanden. Aquarell-Look der Vorlage (weiche Waschungen, helle Pastellfarben) deutlich uebernommen, Inhalt stimmt (rote Jacke, brauner Hund an der Leine, Parkweg, Kamerafahrt). Protokoll enthaelt beide LoRAs als `source: workflow`, Prompt mit Trigger nicht im Protokoll-Prompt (steht im Workflow).
- Stärken / Schwächen: **Merkmalsuebernahme sichtbar:** im 5-s-Clip hat der junge Mann graue Haare wie der alte Fischer auf der Vorlage, im 3-s-Clip nicht (ein Lauf je Laenge, kein Beleg fuer Zusammenhang mit der Laenge). Das entspricht der Warnung im Abschnitt der Seite Video (Stilvorlage nicht der Figur aehnlich waehlen; Gesichts-/Haarmerkmale der Vorlage koennen uebergehen). Nur eine Stilvorlage (Aquarell), keine Anime-Vorlage mit dem Studio-Workflow geprueft (in den frueheren Tests war der Effekt der LoRA dort schwach); keine Stilmetrik.
- Laufzeit / VRAM: 99 s (3 s, erster Lauf inkl. Modellladen) und 95 s (5 s, warm); Sampling ca. 10 s je Schritt (8 Schritte), danach Dekodieren und Speichern.
- Empfehlung: **einsetzen** fuer Stil-Clips mit stark abweichender Vorlage (Aquarell, Illustration); Stilvorlage ohne markante Figur waehlen oder die Figur im Inhalt bewusst anders beschreiben; mehrere Seeds erzeugen und auswaehlen. Workflow bleibt `experimental`.
- Belege: `Bilder/Data/video/2026-12-09/stil_clip_v01.mp4`, `stil_clip_v02.mp4`, Kontaktbogen `stil_clip_kontakt_v01_v02.png` (lokal, nicht im Repo); Stilvorlage als Kopie in `Bilder/ref/Stil-Test/`.

### 2026-12-09 – Oberflaechen-Laeufe: Hochskalieren im Charakter-Editor (SeedVR2) und Clip-Nachbearbeitung `video.post_full.1`
- System: CachyOS, RTX 3060 Ti (8 GB), echtes ComfyUI (ueber die Oberflaeche gestartet), Aufruf jeweils ueber die Oberflaeche (nicht ueber Skript oder API).
- Setup/Ergebnis: **Hochskalieren** (`seedvr2.upscale.1`, Knopf im Charakter-Editor, Ausgangsfoto Jessy Fraser): 1792x2400 -> 3584x4800, 30 s Laufzeit laut Protokoll (ca. 40 s gesamt), Ergebnis ungeprueft, nicht freigegeben. **Clip nachbearbeiten** (`video.post_full.1`, Seite Video, Clip `studio_test_bogen_v01`): 768x448/24 Bilder/s/49 Bilder -> 1536x896/48 Bilder/s/97 Bilder, Ton erhalten, 7 s, Quelle unveraendert (SHA-256 gleich). Beides ohne Fehler.
- Stärken / Schwächen: nur je ein Lauf, Bildqualitaet der Nachbearbeitung nicht beurteilt, Gesichtsaehnlichkeit nach dem Hochskalieren nicht gemessen.
- Empfehlung: Knoepfe sind benutzbar; die frueheren Messwerte (SeedVR2: Gesicht ca. 0,07 weniger Aehnlichkeit) bleiben gueltig.
- Belege: `Bilder/Data/charakter_Jessy-Fraser/2026-12-09/hochskaliert_v01.png`, `Bilder/Data/video/2026-12-09/studio_test_bogen_48fps_v01.mp4` (lokal, nicht im Repo).

### 2026-12-07 – LTX Ingredients (Studio-Workflow): 5 Seeds je Konfiguration, 97 Bilder, Hintergrund, Nachbearbeitung
- System: CachyOS, RTX 3060 Ti (8 GB), `--lowvram`, echtes ComfyUI, Engine `Engine.generate` (Muster `Bilder/Data/ltx_ingredients_studio_2026-12-07/run.py`).
- Setup: `ltx.ingredients.2/3/4`, 768x448 bzw. 448x768, 73 Bilder, Seeds 11–15; Quellbilder Jessy Fraser (erfundene Figur): Nahaufnahme frontal und Dreiviertel aus dem Close-up-Bild, Oberkörper (und Dreiviertel-Oberkörper) aus dem Charakterbogen. Gesichtsähnlichkeit (InsightFace, `qc-face`-Engine) über jedes 6. Bild (13 Bilder je Clip) gegen die frontale Nahaufnahme `ref_front_closeup`. Konfigurationen: L3 = Querformat, 3 Bilder; L2 = Querformat, 2 Bilder (nur die zwei Nahaufnahmen); P3 = Hochformat, 3 Bilder; P4 = Hochformat, 4 Bilder (vier Ansichten, 3 Bilder + Dreiviertel-Oberkörper).
- Ergebnis (Median der Bild-Mediane je Seed, in Klammern Spanne der 5 Seeds): **L3 0,61 (0,51–0,71)**, **L2 0,66 (0,44–0,67)**, **P3 0,58 (0,57–0,66)**, **P4 0,61 (0,59–0,68)**. Alle 20 Läufe fehlerfrei; Laufzeit meist 97–101 s, zwei Ausreißer mit 149/155 s (vermutlich Auslagerung, nicht untersucht), P3 Seed 11 mit 119 s.
- **97 Bilder (4 s), L3 Seed 11:** 122,5 s, Gesichtsähnlichkeit Median 0,68 (15 Bilder), kein RAM-Problem: `scripts/linux/ramwatch.sh` (Abbruch unter 2500 MB frei) hat in keinem der 24 Läufe ausgelöst. Der Tiefstwert des freien Speichers wurde in diesem Lauf nicht mitgeschrieben (nur ob der Wächter auslöst); ein späterer Lauf der Nachbearbeitung lag bei mindestens 17 GB frei.
- **Hintergrund:** Prompt mit Ort („standing in a dim rehearsal room“ + Lichtangabe) → Randhelligkeit im Clip 39–53 (0–255), der Raum wird übernommen; Prompt ohne Ort und Licht (L3nobg, 3 Seeds) → Randhelligkeit 188–209, d. h. der weiße Studiohintergrund des Bogens wird in allen 3 Läufen übernommen. Folgerung: Ort und Licht immer in die Szene schreiben, sonst erbt der Clip den Bogen-Hintergrund. Gesichtsähnlichkeit bei L3nobg Median 0,53–0,70.
- Stärken / Schwächen: Gesichtstreue brauchbar, aber streuend (0,44–0,71 je Seed); einzelne Seeds fallen auf 0,44–0,51. In Clips mit Kopfdrehung sinkt der Mindestwert (L2: 0,10–0,14 in zwei Clips, Ursache nicht geprüft, wahrscheinlich Kopfdrehung). Nur 2 Nahaufnahmen (L2) schlägt 3 Bilder nicht eindeutig (nicht gesondert gemessen, welches Bild wofür sorgt).
- Empfehlung: Standard L3 (zwei Nahaufnahmen + Oberkörper) oder L2; mehrere Seeds erzeugen und mit `qc-face` auswählen; 97 Bilder sind auf 8 GB möglich (ca. 2 Min).
- Belege: `Bilder/Data/ltx_ingredients_seeds_2026-12-07/` (24 Clips, Bögen, Protokolle, `kontaktbogen_seeds.png`, `score.txt`, `run.py`, `score.py`; lokal, nicht im Repo).

### 2026-12-07 – Nachbearbeitung `video.post_full.1` (RIFE x2 + NVIDIA VSR x2) mit einem Ingredients-Clip (mit LTX-Ton)
- System: CachyOS, RTX 3060 Ti (8 GB), echtes ComfyUI, Engine mit `source_video`.
- Setup: Quelle = Ingredients-Clip L3 Seed 11 (768x448, 24 Bilder/s, 73 Bilder, 3,0 s, mit Ton), Workflow `video.post_full.1`.
- Ergebnis: **funktioniert.** Ausgabe 1536x896, 48 Bilder/s, 145 Bilder, 3,02 s, Ton bleibt erhalten (Dauer 3,01 s → 3,02 s). Laufzeit laut Protokoll 10,3 s (Modelle waren warm, direkt nach dem Seed-Lauf; die Oberfläche nennt etwa 1 Minute bei kaltem Start); freier Arbeitsspeicher während des Laufs mindestens 17 GB.
- Oberfläche: Der Ingredients-Clip (Projekt `video`, Workflow `ltx.ingredients.2`) erscheint in der Clip-Liste „Clip nachbearbeiten“ (Filter geprüft über `/api/results`: 1 von 1 Clip, Filter lässt ihn durch). Den Lauf selbst habe ich über die Engine gemacht, nicht über den Knopf der Oberfläche.
- Belege: `Bilder/Data/ltx_ingredients_seeds_2026-12-07/s_L3_11_48fps_v01.mp4` (lokal, nicht im Repo).

### 2026-12-06 – H3 Style Transfer LoRA (Ashmotv, DS-1080) – Nachtest mit stark abweichendem Stil (Aquarell)
- System: CachyOS
- Setup: wie der Eintrag darunter (`scripts/h3_style_test.py`, jetzt mit `--words`/`--content`), aber Stilreferenz = Aquarell-Porträt eines alten Fischers (Krea 2, „airy anime watercolor“), Inhalt bewusst anders: junger Mann in roter Jacke mit braunem Hund im Sommerpark; Stil-Stichworte „airy anime watercolor, soft washes, pale pastel colors“; Seeds 1 und 2; S_a (nur Style-LoRA, 28 Schritte), S_b (Style-LoRA + Turbo v0.1, 8 Schritte), S_c (nur Turbo, 4 Schritte, gleiche Referenz, Prompt ohne Trigger).
- Ergebnis: **gut: die LoRA wirkt eindeutig.** S_a und S_b zeigen Aquarell-Optik (weiche Flächen, helle Pastellfarben) in beiden Seeds; S_c (gleiche Referenz, ohne LoRA) bleibt **fotorealistisch**. Damit ist der Befund aus dem ersten Test (Anime-Referenz, kaum Unterschied) erklärt: dort lag die Referenz schon nahe am Ziel. Nebeneffekt: Merkmale der Referenzfigur lecken in den Inhalt (der junge Mann bekommt graues Haar in S_a/S_b in beiden Seeds, S_c nicht); die Jacke bleibt rot, der Hund stimmt. Nur 2 Seeds, nur 1 Stilreferenz, Sichtprüfung je eines Bildes pro Clip.
- Stärken / Schwächen: S_b (Turbo + Style, 8 Schritte) ist praktisch gleich gut wie S_a bei halber Zeit; die Warnung der Karte (8 Schritte schwächen den Stil) trat hier nicht auf. **`dotscore` taugt in diesem Aufbau nicht:** Werte bis 0,04 (auch S_c bis 0,009) kommen vom hellen Grün der Bäume (Farbfenster gelbgrün); ein Punktraster war auf dem Kontaktbogen nicht zu sehen, aber nicht bei voller Auflösung geprüft.
- Laufzeit / VRAM: S_a 173-175 s, S_b 89 s, S_c 67 s (mit Neustart/Modellladen), 8 GB ok.
- Empfehlung: für Stil-Clips mit stark abweichendem Stil **S_b** einsetzen (Style-LoRA 1,0 + Turbo v0.1, 8 Schritte, Prompt-Format der Karte, Stil-Stichworte); Referenzfigur nicht mit der Zielfigur verwechselbar wählen (Merkmalsübernahme). Noch kein Studio-Workflow und kein Katalogeintrag; das wäre der nächste Schritt (feste Workflow-Variante auf der Seite Video).
- Belege: `Bilder/Data/h3_civitai_tests/styletest2/` (6 Clips, `styletest.jsonl`, `kontakt_ref_a_b_c.png`, Stilreferenz; lokal, nicht im Repo)

### 2026-12-06 – H3 Style Transfer LoRA (Ashmotv, DS-1080) – Stil aus Referenzbild auf Ref2VA-Clip
- System: CachyOS
- Setup: `scripts/h3_style_test.py`, H3 Ref2VA pruned int8, LoRA `h3_style_transfer_DS_step1080` (155 MB, Stärke 1,0), Stilreferenz = NoobAI-Anime-Bild (Bild 1), 672x384, 73 Bilder, Prompt im Format der Modellkarte (`Styl3_transf3r, Use <Picture 1> as the exact style reference. …` plus Stil-Stichworte), Seeds 1 und 2. Drei Konfigurationen: **S_a** nur Style-LoRA, 28 Schritte, res_multistep/beta (Werte der Modellkarte); **S_b** Style-LoRA + Turbo v0.1, 8 Schritte, er_sde/beta; **S_c** nur Turbo v0.1, 4 Schritte, gleiche Referenz, Prompt ohne Trigger (Vergleich).
- Ergebnis: **brauchbar, Wirkung der LoRA nicht eindeutig belegt.** S_a und S_b liefern Anime-Optik wie die Referenz, ohne Punktraster. Aber auch S_c (ohne Style-LoRA, Bild trotzdem als Referenz) übernimmt viel von der Referenz (Farben, Stil); der Unterschied der LoRA ist auf Sicht klein. In S_a/S_b erscheint teils das Buch aus dem Referenzbild (Inhalt „leckt“), obwohl der Prompt nur Stil verlangt; der Prompt beschrieb bewusst eine ähnliche Figur (blond, schwarzes Shirt), das verfälscht den Vergleich. Nur 2 Seeds, nur 1 Stilreferenz, Sichtprüfung an je einem Bild pro Clip, keine Stilmetrik.
- Stärken / Schwächen: läuft mit nativen Knoten (`LoraLoaderModelOnly`, `MiniMaxH3ReferenceToVideo`), keine Custom Nodes; die Karte warnt, dass 8 Schritte den Stil schwächen. Nicht getestet: Videoreferenz als Stil, Stärke 0,75/1,25, Kombination mit der zweiten LoRA der Autoren, andere Stile (Foto, Linolschnitt).
- Laufzeit / VRAM: S_a 178-179 s, S_b 93 s, S_c 68-69 s (je mit Neustart/Modellladen), 8 GB ok.
- Empfehlung: Stufe „Referenzbild reicht oft schon“ prüfen, bevor die LoRA ins Studio kommt; Nutzen der LoRA erst mit einem Vergleich an einem Stil, der nicht schon über das Referenzbild kippt (z. B. Foto-Szene mit Linolschnitt-Referenz). Noch nicht in einen Workflow aufgenommen, nicht in `lora_catalog.json`.
- Belege: `Bilder/Data/h3_civitai_tests/styletest/` (6 Clips, `styletest.jsonl`, `kontakt_ref_a_b_c.png`, Stilreferenz; lokal, nicht im Repo)

### 2026-12-06 – H3 Ref2VA Turbo-LoRA v1.1 (8 Schritte, 768p) gegen v0.1 (4 Schritte) – Punktraster, Zeit, Bewegung
- System: CachyOS
- Setup: `scripts/h3_turbo_compare.py`, H3 Ref2VA pruned int8 (nur Basis, ohne LTX), 640x352, 243 Bilder (10 s), verkleinerter Aufbau: 3 Bilder (Jessy Ganzkörper, Portrait, Ort `TEST_szene_buch`) + Tanzvideo + Musik, Seeds 11, 12, 13, 7; ComfyUI vor jedem Lauf neu gestartet. A = `minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16` (Standard), 4 Schritte; B = `minimax_h3_ref2v_turbo_8step_v1.1_768p_comfyui_bf16` (1956 MB, SHA-256 gegen HF geprüft), 8 Schritte, sonst gleich (er_sde, beta). Die 5-Personen-Referenzen der früheren Reihe gibt es nicht mehr (`Bilder/` am 2026-12-05 geleert), die Werte sind deshalb nicht direkt mit den alten vergleichbar.
- Ergebnis: **kein Gewinn für den Standard.** Punktraster: A 3 von 4 Seeds exakt 0, Seed 7 mit 0,000002 (sauber); B 4 von 4 exakt 0. Mit nur 3 Bildern und ohne die bekannten Problem-Aufbauten trat das Raster aber auch mit A nie auf, der Test kann es nicht unterscheiden. Zeit: A 327-347 s, B 547-603 s (ca. 1,75-fach). Bewegung (mittlere Bilddifferenz bei 4 Bildern/s): A 5,5-5,9, B 3,7-4,1 (**ca. 30 % weniger Bewegung**, an allen 4 Seeds); Sichtprüfung eines Bildes je Clip: beide Figuren stimmen, Kleidung/Tattoos/Stiefel ok, B steht ruhiger (Tanz weniger ausgeprägt).
- Stärken / Schwächen: v1.1 sauber, aber langsamer und ruhiger; Tanzvideo wird schwächer übernommen. Offen: Test mit dem früheren 5-Personen-Aufbau, 4-Schritt-Variante v1.0 (`ref2v_turbo_4step_v1.0_768p`, nicht geladen), höhere Auflösung 768p.
- Laufzeit / VRAM: siehe oben, 8 GB ok, kein RAM-Abbruch bei 10 s.
- Empfehlung: **v0.1 bleibt Standard.** v1.1 nur als Option, wenn ruhigere Bewegung gewünscht ist; nicht im Workflow ergänzt.
- Belege: `Bilder/Data/h3_civitai_tests/turbocompare/` (8 Clips, `turbocompare.jsonl`, `kontakt_v01_links_v11_rechts.png`; lokal, nicht im Repo)

### 2026-12-07 – Studio-Workflow `ltx.ingredients.2/3/4` (Referenzbogen automatisch aus 2–4 Bildern)
- System: CachyOS
- Setup: Studio-Engine (`Engine.generate`) baut den Bogen selbst (`ingredients_sheet.py`, Querformat 1728x1008 / Hochformat 1008x1728), Workflow `ltx/ltx_ingredients_1.json` (distilled int8 + Ingredients 1,0, 8 Schritte, mit Ton), 768x448 bzw. 448x768, 73 Bilder, Bilder aus dem Charakterbogen und den Nahaufnahmen von Jessy Fraser (erfundene Figur); Prompt mit Figurenbeschreibung (`CHARACTER`) und Szene. 3 Läufe über die Engine (echtes ComfyUI) plus 1 Auftrag über die Studio-API (`/api/generate`, Warteschlange).
- Ergebnis: **gut, wie im Handtest.** 3 Bilder (Nahaufnahme frontal und Dreiviertel, Oberkörper): Gesichtsähnlichkeit 0,66–0,74 über den ganzen Clip. 2 Bilder: 0,66 bis zur Kopfdrehung, danach Rückansicht. 4 Bilder Hochformat: folgt den Ansichten der Bilder (frontal, Dreiviertel, Seite, Rücken), Wert 0,66 → 0,14. API-Auftrag (2 Bilder, 49 Bilder): fertig in 85 s, Protokoll mit Originalen, Bogenangaben und Variablen, Bogen im Unterordner `_sheets`.
- Stärken / Schwächen: Bogenbau ohne Verzerrung, Originale unverändert; Clip übernimmt die Ansichten der Bilder in ihrer Reihenfolge (bei Bedarf nur frontale Bilder wählen). Nur wenige Seeds, 97 Bilder und Windows ungetestet; Gesichtsmessung nur als Hinweis.
- Laufzeit / VRAM: 97–159 s je Clip (73 Bilder), 85 s bei 49 Bildern; 8 GB reichen mit `--lowvram`.
- Empfehlung: einsetzen, wenn Figurentreue im Clip wichtiger ist als freie Bewegung; Doku `docs/LTX_INGREDIENTS.md`.
- Belege: `Bilder/Data/ltx_ingredients_studio_2026-12-07/` (3 Clips, Bögen, Kontaktbogen, `run.py`). Lizenz: LTX-2 Community License, Text nicht gelesen.

### 2026-12-07 (Nachtest) – LTX-2.3 IC-LoRA Ingredients 0.9: Bogen mit großen Gesichtern, mehrere Seeds
- System: CachyOS
- Setup: wie der erste Test (`scripts/ltx_ingredients_test.py`, 768x448, 73 Bilder, 8 Schritte, Stärke 1,0), aber neuer Bogen `sheet_closeup.png` im Seitenverhältnis des Clips (1728x1008, 2x2: Nahaufnahme frontal, Nahaufnahme Dreiviertel, zwei Oberkörper aus dem Charakterbogen; Gesichter statt 30 nun ca. 85 px im Clip) und angepasster Prompt (Bogen mit Gesichtsmerkmalen beschrieben, Brustbild mit leichter Kopfdrehung). Seeds 1, 2, 3 (Läufe b1–b3). Vergleich mit dem alten Bogen und altem Prompt, Seeds 1 und 3 (c1, c3) plus Lauf a2 (Seed 2). Gesichtsähnlichkeit (InsightFace, `qc-face`) über jedes 6. Bild gegen die frontale Nahaufnahme; Auswertung `score.py`.
- Ergebnis: **deutlich besser mit dem neuen Bogen.** Neuer Bogen: Median der Ähnlichkeit 0,73 / 0,72 / 0,59 (Seeds 1/2/3; Maximum 0,66–0,75), alter Bogen: 0,22 / 0,26 / 0,25 (Maximum 0,36–0,39). Alle 5 Läufe ohne Fehler, 63–99 s je Clip (73 Bilder).
- Stärken / Schwächen: Gesicht, Haar, Tattoos und Shirt bleiben über den Clip stabil und erkennbar dieselbe Figur. Schwächen: Seed 3 beginnt in Seitenansicht vor dem weißen Studiohintergrund des Bogens (Hintergrund aus dem Bogen übernommen, Wert steigt erst nach der Drehung zur Kamera); Seeds 1 und 2 drehen den Kopf kaum, Bewegung gering. Der alte Bogen liefert weiter die Ansichten in Bogen-Reihenfolge. Die Messung nutzt als Referenz ein Bild, das im neuen Bogen selbst enthalten ist (Kopierneigung nicht ausgeschlossen, die Clips zeigen aber Kamera-/Lichtwechsel und Kopfbewegung).
- Laufzeit / VRAM: 63–99 s, 8 GB reichen mit `--lowvram`.
- Empfehlung: Ingredients mit einem **clip-formatigen Bogen mit großen Gesichtern** ist eine brauchbare Option für Figurentreue (besser als die bisherigen Ref2VA-Werte von 0,37–0,43, aber anderer Messaufbau, nicht streng vergleichbar). Vor einem Studio-Workflow: Bogen automatisch aus Charakterkarten bauen, Hintergrundübernahme prüfen, Bewegungsstärke im Prompt testen.
- Belege: `Bilder/Data/ltx_ingredients_2026-12-07/` (b1–b3, c1, c3, Bogen, Vergleichsbild `cmp_b_c.png`, `score.py`, Workflow-JSONs). Lizenz: LTX-2 Community License, Text nicht gelesen.

### 2026-12-07 – LTX-2.3 IC-LoRA Ingredients 0.9 (distilled int8) – Referenzbogen → Clip
- System: CachyOS
- Setup: `scripts/ltx_ingredients_test.py` (direkt an ComfyUI, kein Studio-Workflow): LTX-2.3 distilled 1.1 int8 convrot + `ltx-2.3-22b-ic-lora-ingredients-0.9` (Stärke 1,0, 1,3 GB, Datei vom Benutzer nach Hugging-Face-Zustimmung geladen, Größe stimmt, Hash lokal) + Custom Node ComfyUI-LTXVideo (Commit ced6bad); Referenz = Jessy-Fraser-Charakterbogen (4 Ansichten, 3072x1536) als Standbild-Video auf 768x448 gestreckt; Prompt im Format der Modellkarte (Bogen beschreiben, dann Zielszene), 8 Schritte (Sigmas des Lightricks-Beispiels, euler_ancestral_cfg_pp, CFG 1), mit Ton. Lauf A1: 49 Bilder (Gehen im Tunnel, Totale), Lauf A2: 73 Bilder (Brustbild, Kopfdrehung), je 1 Seed.
- Ergebnis: **funktioniert technisch, Treue mäßig.** Beide Läufe ohne Fehler: A1 117 s (kalt), A2 69 s, RAM unkritisch. Haare (lang, wellig, blond mit dunklem Ansatz), Tattoos an Armen und Brust, schwarzes Shirt, Cargohose und Stiefel stimmen mit dem Bogen überein; die Figur ist als dieselbe Person erkennbar. Gesichtsähnlichkeit (InsightFace) in A2 frontal 0,30–0,34, bei Drehung bis 0,06 (Stufe „weicht ab“); A1 Gesicht zu klein/angeschnitten (0 Treffer).
- Stärken / Schwächen: Der Clip übernimmt die Ansichten des Bogens in dessen Reihenfolge (Frontal, Dreiviertel, Seite, Rücken) statt nur die Kopfdrehung aus dem Prompt; die Gesichter sind auf dem gestreckten 2:1-Bogen nur etwa 30 px groß, daher wenig Gesichtsdetail. Bogen wird gestreckt (2:1 auf 768x448). Nur ein Seed je Szene, Ergebnis nicht gesichert reproduzierbar.
- Laufzeit / VRAM: 69–117 s für 49–73 Bilder bei 768x448, 8 GB reichen mit `--lowvram`.
- Empfehlung: als Option für Clips mit konsistenter Kleidung/Haaren/Tattoos nutzbar; für Gesichtstreue weiter Ref2VA (0,37–0,43). Vor einem Studio-Workflow: Bogen im Seitenverhältnis des Clips (Ansichten größer) und mehrere Seeds testen.
- Belege: `Bilder/Data/ltx_ingredients_2026-12-07/` (a1.mp4, a2.mp4, Kontaktbögen, Workflow-JSON, Prompts). Lizenz: LTX-2 Community License, Text nicht gelesen.

### 2026-12-07 – Illustrious-LoRA „Add Micro Details“ v7 auf NoobAI-XL v1.1
- System: CachyOS
- Setup: wie die anderen SDXL-LoRA-Tests (`scripts/sdxl_lora_test.py`): `AddMicroDetails_Illustrious_v7.safetensors` (Civitai 1377820, v7.0_Illustrious, 218 MB, SHA-256 gegen Civitai-Angabe geprüft; vom Benutzer geladen), Trigger `addmicrodetails`, Stärke 0,8, 2 Prompts x 2 Seeds, je ohne/mit LoRA
- Ergebnis: **gut mit Einschränkung.** Alle 8 Bilder ohne Fehler; mehr Detail und Textur (Pflaster, Laub, Haare, Kleidungsfalten).
- Stärken / Schwächen: Der Stil bleibt nicht gleich: Der Look wird halbrealistischer und malerischer, die Komposition ändert sich bei gleichem Seed stark (Figur im Action-Prompt wirkt älter/realistischer, Hintergrundfarben anders). Kein reines Detail-Plus.
- Laufzeit / VRAM: 12 s je Bild, 8 GB reichen.
- Empfehlung: bei Anime-/Comic-Entwürfen mit niedrigerer Stärke (0,4–0,6) probieren (ungetestet); nicht mit Flat Color kombinieren.
- Belege: `Bilder/Data/sdxl_microdetails_lora_2026-12-07/` (Kontaktbogen, Ausschnitt, results.json). Lizenz: Civitai-Seite nicht vollständig geprüft.

### 2026-12-07 – Illustrious-LoRA „Flat Color – Style“ v2 auf NoobAI-XL v1.1
- System: CachyOS
- Setup: wie Cartoon-Test (`scripts/sdxl_lora_test.py`, LoRA-Slot `sdxl_illustrious`): `illustrious_flat_color_v2.safetensors` (Civitai 1132089, v2.0 Illustrious, 218 MB, SHA-256 gegen Civitai-Angabe geprüft), Trigger `flat color, no lineart`, Stärke 1,0, 2 Prompts x 2 Seeds, je ohne/mit LoRA
- Ergebnis: **gut.** Alle 8 Bilder ohne Fehler; klar flächiger Stil ohne Konturlinien, vereinfachte Hintergründe.
- Stärken / Schwächen: Stil-Wirkung deutlich, stärker als die Cartoon-LoRA. Nebenwirkung: Figuren werden teils kleiner und weiter weg (Action-Prompt), Komposition ändert sich bei gleichem Seed; Details und Schatten fallen weg.
- Laufzeit / VRAM: 10–12 s je Bild, 8 GB reichen.
- Empfehlung: einsetzen für Flat-/Vektor-Look; für nahe Figuren „close-up“/„upper body“ im Prompt ergänzen (ungetestet).
- Belege: `Bilder/Data/sdxl_flatcolor_lora_2026-12-07/` (Kontaktbogen, results.json). Lizenz: Civitai-Seite nicht vollständig geprüft.

### 2026-12-07 – Illustrious-LoRA „Cartoon styles“ (Beta) auf NoobAI-XL v1.1 – Stil-LoRA im SDXL-Slot
- System: CachyOS
- Setup: `sdxl.noobai.t2i.1` jetzt mit LoRA-Slot (Basis `sdxl_illustrious`, nur Modell-Anteil, kein Text-Encoder); LoRA `illustrious_cartoon_style_beta.safetensors` (Civitai 1745229, Version Beta – Illustrious, 218 MB, SHA-256 gegen Civitai geprüft), Trigger `S-cartoon`, Stärke 1,0, 2 Prompts x 2 Seeds, je ohne/mit LoRA (gleiche Seeds), `scripts/sdxl_lora_test.py`
- Ergebnis: **mäßig.** Alle 8 Bilder ohne Fehler. Mit LoRA flachere Formen, gedämpftere Farben und grafischerer Look, aber kein klarer Western-Cartoon-/Game-Grafik-Stil; Komposition ändert sich bei gleichem Seed deutlich.
- Stärken / Schwächen: Slot funktioniert (Hash und Trigger im Protokoll, Warnung „ungetestet“ vor dem Test). Stil-Wirkung eher subtil; G-cartoon (weich), höhere Stärke (1,2) und Text-Encoder-Anteil nicht getestet.
- Laufzeit / VRAM: 10 s je Bild, 8 GB reichen, LoRA kostet keine messbare Zeit.
- Empfehlung: als optionaler Stil-Zusatz behalten; für starken Cartoon-Look weitere Stärken/Trigger testen. Flat Color v2 und Add Micro Details v7 stehen noch aus (Civitai-Download braucht Anmeldung).
- Belege: `Bilder/Data/sdxl_cartoon_lora_2026-12-07/` (Kontaktbogen, results.json). Lizenz: Civitai-Seite nicht vollständig geprüft, kommerzielle Nutzung unbekannt.

### 2026-12-06 – NoobAI-XL v1.1 (SDXL/Illustrious-Familie) – Anime/Comic als eigene Engine `sdxl`
- System: CachyOS
- Setup: `sdxl.noobai.t2i.1` (Checkpoint `NoobAI-XL-v1.1.safetensors`, 7,1 GB, SHA-256 gegen Hugging Face geprüft; euler_ancestral, 28 Schritte, CFG 5, 3:4 Standard), Tag-Prompts mit Qualitäts-Tags, 3 Prompts (Anime-Szene, Comic-Action, Flachfarb-Portrait) x 2 Seeds, `scripts/sdxl_test.py`
- Ergebnis: **gut.** Alle 6 Bilder ohne Fehler, Stile sauber (Anime-Parkbank mit Buch, Comic mit Rasterpunkten und Speedlines, Flachfarb-Portrait).
- Stärken / Schwächen: sehr schnell; Prompt-Treue bei Haar, Kleidung und Szene gut, Seeds schwanken in Details (Pose, Kleidungsfarbe). Gelegentlich Pseudo-Schrift/Logo im Bild (einmal „SODINK“); Hände nicht gezielt geprüft; keine Referenztreue (nur Text-zu-Bild), Gesichtsmetrik nicht anwendbar. Die Studio-Warnung „Filter-Wort masterpiece“ ist für SDXL-Tags unpassend (nur Hinweis).
- Laufzeit / VRAM: 10 s je Bild (erstes 14 s), 8 GB reichen.
- Empfehlung: einsetzen für Anime-/Comic-Stile und Entwürfe; für Figurentreue weiter Referenz-Engines nutzen. Illustrious-LoRAs offen (nur passende Basis, Pony-LoRAs laufen nicht).
- Belege: `Bilder/Data/sdxl_2026-12-06/` (Kontaktbogen, results.json). Lizenz: fair-ai-public-license-1.0-sd mit Zusatzbedingungen (Modellseite prüfen).

### 2026-12-06 – H3 Image + Pose-Transfer-LoRA (supermansundies v2) – Figur in eine Vorlagen-Pose bringen
- System: CachyOS
- Setup: `h3image.pose_transfer.1` (H3 Image int8, LoRA `minimax-h3-image_pose-transfer_v2` 1.0, 6 Schritte, 3:4), Bild 1 = Pose-Foto, Bild 2 = Jessy Fraser (Ganzkörper); Prompt im Wortlaut des Autors; 3 Posen x 2 Seeds, `scripts/pose_transfer_test.py`
- Ergebnis: **brauchbar für stehende Posen, nicht für sitzende.** Arme-hoch/Beine-gespreizt wird beide Seeds genau übernommen, Hintergrund und Outfit von Bild 2 bleiben; die sitzende Pose auf der Bank (Buch, zwei Vorlagen) wird nicht übernommen, stattdessen entstehen stehende Posen (Hand an der Stirn, Hände in Taschen).
- Stärken / Schwächen: Gesichtsähnlichkeit zur Figur 0,34 bis 0,51 (Mittel 0,41; Ganzkörper, kleines Gesicht; Vorlagen zeigen selbst Jessy, Wert daher nicht überzubewerten). Tätowierungen und Kleidung bleiben stabil; Make-up und Gesicht schwanken je Seed.
- Laufzeit / VRAM: 30 s bis 73 s je Bild (erster Lauf mit Modellladen), 8 GB reichen.
- Empfehlung: für zusätzliche Stehposen im Referenzpaket einsetzen; sitzende/verdrehte Posen und Gesichtstreue anderweitig lösen. Katalogstatus „getestet (eingeschränkt)“, nur über den festen Workflow.
- Belege: `Bilder/Data/pose_transfer_2026-12-06/` (Kontaktbogen `kontaktbogen.jpg`, `results.json`); LoRA SHA-256 0bb3f6ff…, Quelle Hugging Face supermansundies/Minimax-H3-Image-Pose-Transfer-Lora (Apache-2.0).

### 2026-12-06 – QC-Bildfehler: Schärfe-Schwellen an künstlich verschlechterten Bildern, Komposition (abgeschnittenes Gesicht)
- System: CachyOS
- Setup: Laplace-Varianz (Grau, lange Seite 1024) an 40 zufällig gewählten echten Ergebnisbildern, jeweils unverändert, weichgezeichnet (Gauß r=1,2,3,5,8), aus 1/2 und 1/4 Größe hochskaliert und als JPEG Qualität 8; Komposition mit InsightFace-Gesichtsrechteck an einem Bild und vier künstlich beschnittenen Varianten.
- Ergebnis: Schärfe: Originale Median 583 (39 von 40 „passt“), Weichzeichnen ab r=2 praktisch immer „weicht ab“, r=1 meist „unsicher“, Hochskalieren aus 1/2 zu 85 % markiert, aus 1/4 zu 98 %, JPEG-Artefakte nicht erkannt (Median 343, wie erwartet, die Prüfung misst nur Weichheit). Schwellen 40/100 bleiben. Komposition: Gesicht rechts und oben abgeschnitten erkannt; links und stark beschnitten findet der Detektor kein Gesicht mehr und meldet „nicht beurteilt“.
- Stärken / Schwächen: Echte Fehlerbilder (Anatomie, Textreste) fehlen weiterhin; nur künstliche Verschlechterung. Flache Produktbilder auf Weiß werden zu hart bewertet (Tasse Schärfe 25).
- Laufzeit / VRAM: CPU, unter einer Sekunde je Bild (Schärfe), InsightFace-Erkennung wenige Sekunden.
- Empfehlung: Schärfe/Belichtung als Hinweis einsetzen; Komposition nur als Warnung bei abgeschnittenen Gesichtern.
- Belege: `tests/unit/test_qc_checks.py`, `docs/QC_ERWEITERT.md`.

### 2026-12-06 – QC-Korrekturlauf (Segment-Swap aus dem Ergebnisbild heraus): Buch durch Tasse
- System: CachyOS
- Setup: `POST /api/qc/fix` (Studio-Oberfläche, isolierte Datenkopie, ComfyUI über das Studio gestartet und danach beendet), `qwen.segment_swap`, Bild 1 = fertiges Ergebnis (Szene „Bank mit Buch“), Bild 2 = rote Tasse, `SEGMENT` = "book", Prompt "Replace the book with the matching item from image 2. Keep everything else unchanged." (raw_prompt), Seed 7, 16:9. Zweiter Lauf auf dem schon korrigierten Bild (Tasse statt Buch) mit demselben Stichwort "book".
- Ergebnis: Lauf 1 gut: Buch durch die rote Tasse mit Henkel ersetzt, Person, Gesicht, Tattoos, Bank und Hintergrund auf Sicht unverändert, Hände halten die Tasse natürlich. Lauf 2 (kein Buch im Bild): die vorhandene Tasse wurde durch die Referenztasse ersetzt, Bild sonst gleich; das Stichwort "book" fand also die Tasse und tauschte sie, ohne Meldung. Das Original und sein Sidecar blieben unverändert, das neue Bild ist ungeprüft.
- Stärken / Schwächen: Das Stichwort entscheidet allein, was ersetzt wird; ein falsches Stichwort wird ohne Warnung auf irgendein ähnliches Objekt angewendet. Ausgabe 1360x768 statt 1280x720 (wie beim Segment-Swap-Neutest). Nur ein Szenenbild, ein Objekt, ein Seed je Lauf, nur Objekt getestet (kein Ort, keine Kleidung).
- Laufzeit / VRAM: 74 s (erster Lauf mit Modellladen) und 57 s, 8 GB ok.
- Empfehlung: einsetzen für Objektaustausch aus der Qualitätsprüfung; Stichwort sorgfältig wählen und das Ergebnis immer ansehen.
- Belege: `Bilder/Data/enginetest/2026-12-06/qcfix-buch-tasse_v01.png`, `qcfix-tasse-erneut_v01.png` (nicht in Git).

### 2026-12-06 – CLIP-Bildvergleich für Referenzen (Ort, Objekt) und Farbwerte (Licht/Stil) als QC-Prüfung
- System: CachyOS
- Setup: vorhandene CLIP-ONNX-Bilderkennung (ViT-B/32, quantisiert, CPU), Kosinus der Bildvektoren zwischen Ergebnis und Referenz; Objekt/Kleidung als Maximum über Gesamtbild plus 2x2- und 3x3-Ausschnitte; Licht/Stil über Helligkeit, Kontrast, Sättigung und Mittelfarbe. Testdaten: vorhandene Ergebnisse unter `Bilder/Data/`, Referenz = Szene „Bank mit Buch“ (`TEST_szene_buch.png`) bzw. rote Tasse.
- Ergebnis: **Ort: trennt brauchbar.** Gleiche Szene (Varianten des Bank-Bildes, Segment-Swap-Ergebnis) 0,89 bis 0,99, Varianten desselben Plattenladens 0,86 bis 0,94, andere Szenen 0,50 bis 0,79. Vorläufige Schwellen: >= 0,88 passt, 0,80 bis 0,88 unsicher, darunter Abweichung. **Objekt/Kleidung: trennt nicht.** Tasse im Segment-Swap-Ergebnis (Ausschnitte) 0,59, in 12 fremden Bildern 0,49 bis 0,64; deshalb wird dort nur der Wert gezeigt, kein Urteil. **Farbwerte:** gleiche Szene Abstand 0,00 bis 0,06; stark stilisierte Bilder (Pixel-Art, Aquarell) 0,29 bis 0,32; aber auch fremde Szenen mit ähnlicher Stimmung nur 0,02 bis 0,06, also grobe Prüfung nur für klare Stil-/Lichtabweichung.
- Stärken / Schwächen: Ort-Test nur an einer Szene und einem weiteren Ort, keine Innen-/Außen-Reihe, nur eine Referenz je Rolle; Kleidung gar nicht getestet; Schärfe-/Belichtungsprüfung an 120 vorhandenen Bildern kalibriert, aber ohne wirklich fehlerhafte Beispiele (nur künstlich weichgezeichnet im Unit-Test). Ein flaches Produktbild (Tasse auf Weiß) fällt mit Schärfe 25 durch die Gesamtbild-Messung.
- Laufzeit / VRAM: CPU, wenige Sekunden je Bild, keine GPU.
- Empfehlung: Ortsvergleich und Format/Schärfe/Belichtung als Hinweis einsetzen; Objekt/Kleidung weiter per Sicht prüfen; Licht/Stil nur als grobe Warnung.
- Belege: `tests/unit/test_qc_checks.py`, `docs/QC_ERWEITERT.md`.

### 2026-12-06 – Testmatrix core-v2: Szene "Kopf gedreht" und Metrik gegen alle drei Jessy-Referenzen
- System: CachyOS
- Setup: `workflows/testmatrix_v2.json`: v1-Matrix plus Szene `profil` (3:4, Dreiviertelansicht, Kopf nach links), 16 neue Bilder (4 Workflows x 4 Seeds); die 48 v1-Bilder neu bewertet mit dem Maximum der Gesichtsähnlichkeit zu `JESSY_portrait`, `JESSY_ganzkoerper`, `JESSY_profil`. Modell-Referenzen unverändert (Portrait + Ganzkörper). Details: `docs/knowledge/testmatrix.md`.
- Ergebnis: gut, 16 von 16 ohne Fehler, Szene "Kopf gedreht" (Mittel): Qwen 0,70 (0,62-0,76), H3 0,66, Klein 9B 0,61, Klein 4B 0,53 (min 0,48). Gesamt (n=16): Qwen 0,78, H3 0,63, 4B 0,62, 9B 0,59. Die Mehr-Referenz-Metrik hebt die Werte nur um 0,01-0,03 an; Klein 9B bleibt in der Bankszene mit 0,46 "unsicher".
- Stärken / Schwächen: Rangfolge aus v1 bleibt, Qwen hält die Identität auch bei gedrehtem Kopf. 4B zeigt ein echtes Profil, verdeckt aber das Brusttattoo; H3 übernimmt den Nasenring der Referenz. Qwen streut in der neuen Szene am meisten (SD 0,06). Die Metrik ersetzt die Sichtprobe nicht. Nur eine Person, eine neue Szene.
- Laufzeit / VRAM: je Bild 15 s (4B), 36 s (H3), 47 s (9B), 49 s (Qwen); 8 GB ok.
- Empfehlung: Matrix `core-v2` als Standard für Wiederholungen nutzen; Standardwerte der Workflows unverändert.
- Belege: `Bilder/Data/testmatrix_2026-12-06_v2/` (`results.json`, `report.md`, `kontaktbogen_profil.jpg` u. a., nicht in Git).

### 2026-12-06 – Testmatrix core-v1: Klein 4B, Klein 9B, Qwen 2511, H3 Image mit 2 Referenzen (3 Szenen x 4 Seeds)
- System: CachyOS
- Setup: `scripts/testmatrix.py`, Konfiguration `workflows/testmatrix.json` (Referenzen `JESSY_portrait` + `JESSY_ganzkoerper`, Szenen Halbtotale 3:4, Ganzkörper 3:4, Bank + Buch 16:9, Seeds 11/22/33/44, Manifest-Standardwerte, kein `--realism`), Workflows `flux2.multiref.2`, `flux2_9b.multiref.2`, `qwen.multiref.2`, `h3image.multiref.2`. 48 Bilder. Gesichtsähnlichkeit gegen `JESSY_portrait`. Methode und Wiederholung: `docs/knowledge/testmatrix.md`.
- Ergebnis: gut, 48 von 48 ohne Fehler, keine Anatomiefehler. Gesichtsähnlichkeit Mittel (n=12): Qwen 0,78 (0,69-0,88), Klein 4B 0,61 (0,49-0,70), H3 Image 0,61 (0,50-0,72), Klein 9B 0,56 (0,38-0,68). Je Szene Halbtotale / Ganzkörper / Bank: 4B 0,70 / 0,61 / 0,54; 9B 0,61 / 0,63 / 0,44; Qwen 0,87 / 0,78 / 0,70; H3 0,69 / 0,62 / 0,52.
- Stärken / Schwächen: Qwen am höchsten und am stabilsten (SD höchstens 0,01), übernimmt aber Pose und Ausdruck der Referenz, übersättigte Farben; die Metrik belohnt dieses Kopieren. Klein 4B liefert in der Halbtotale praktisch dasselbe Gesicht bei allen 4 Seeds (0,70). Klein 9B und H3 fotografischer und vielfältiger; 9B Bankszene nur 0,38-0,57, weil der Kopf gesenkt ist (Metrik winkelabhängig), H3 Ganzkörper streut 0,52-0,67. Nur eine Person, 2 Referenzen, ein Prompt je Szene, Gesichtsmetrik nur zum Portrait.
- Laufzeit / VRAM: Mittel je Bild 4B 14 s, 9B 38 s, H3 45 s, Qwen 55 s (erstes Bild je Modell länger durch Laden); gesamt ca. 30 min, 8 GB ok.
- Empfehlung: Für Referenztreue Qwen, für fotografische Szenen 9B oder H3, für schnelle Entwürfe 4B (wie bisher). Keine Änderung von Standardwerten. Vorschlag: `core-v2` mit Profil-Szene und Metrik gegen alle Referenzen.
- Belege: `Bilder/Data/testmatrix_2026-12-06/` (`results.json`, `report.md`, `kontaktbogen_{halbtotale,ganzkoerper,bank_buch}.jpg`, nicht in Git).

### 2026-12-06 – Klein 9B + Konsistenz-LoRA V2 – Edit ohne Prompt (so wie vom Autor beschrieben), Stärke 0 / 0,5 / 1,0
- System: CachyOS
- Setup: Laut Modellkarte verbessert die LoRA die Konsistenz "ohne Hinweiswörter". Deshalb `flux2_9b.multiref.1` mit leerem Prompt (raw_prompt, die Oberfläche/API akzeptiert den leeren Text), Quelle `JESSY_ganzkoerper`, 1088x1456, Stärke 0, 0,5 und 1,0, Seeds 1 und 2. Gemessen gegen die verkleinerte Quelle: mittlere Pixelabweichung über das ganze Bild, Verschiebung der RGB-Mittelwerte (Helligkeit/Farbstich), mittlere Sättigung (Quelle 9,1) und Gesichtsähnlichkeit; Sichtprobe am Kontaktbogen.
- Ergebnis: kein Gewinn. **Ohne LoRA** gibt Klein 9B das Bild bereits fast unverändert zurück: Abweichung 7,3 / 5,8 (Seed 1 / 2), Gesicht 0,89 / 0,89, leicht dunkler (RGB −4 bis −7 bzw. 0 bis −3), Sättigung 7,9 / 7,8. **Stärke 0,5:** Sättigung näher an der Quelle (9,3 / 9,5), aber heller (RGB +2 bis +7), Abweichung 5,5 / 8,9, Gesicht 0,82 / 0,88. **Stärke 1,0:** deutlich heller (RGB +8 bis +11, Hintergrund aufgehellt), Abweichung 12,4 / 13,5, Gesicht 0,52 / 0,82; bei Seed 1 lächelt die Figur (Ausdruck verändert), bei Seed 2 bleibt der Ausdruck.
- Stärken / Schwächen: Die vom Autor genannten Vorteile (weniger Farbstich, weniger übersättigt) zeigen sich nur als etwas höhere Sättigung bei 0,5, dafür kommt eine Aufhellung hinzu. Kein Vorteil bei Treue zum Original; bei 1,0 sogar Veränderung des Gesichtsausdrucks. Nur eine Quelle, zwei Seeds; der Autor zielt vermutlich auf andere Aufgaben (z. B. mehrstufige Edits, die die Farbe über Wiederholungen driften lassen), die hier nicht geprüft wurden.
- Laufzeit / VRAM: 33 bis 48 s je Bild, 8 GB ok.
- Empfehlung: Konsistenz V2 im Studio nicht verwenden (Szenenwechsel, Edit mit Prompt und Edit ohne Prompt getestet, jeweils kein Nutzen). Eintrag im LoRA-Katalog bleibt „getestet, kein Nutzen“. Nur bei mehrfach hintereinander angewendeten Edits (Drift) wäre ein weiterer Test sinnvoll.
- Belege: `Bilder/Data/enginetest/2026-12-06/cons4-L{0,5,10}-s{1,2}_v01.png`, `cons4_kontaktbogen.jpg` (Spalten: Quelle, ohne LoRA, 0,5, 1,0; Zeilen Seed 1 und 2; nicht in Git).

### 2026-12-06 – Klein 9B ohne LoRA bei 1088x1456 (Vergleichslauf zum Konsistenz-LoRA-Nachtest)
- System: CachyOS
- Setup: Dieselben Edits (T-Shirt rot, Sonnenbrille), Quelle `JESSY_ganzkoerper`, `flux2_9b.multiref.1` **ohne** LoRA, 1088x1456, Seeds 1 und 2, raw_prompt; gemessen wie im Nachtest (Pixelabweichung im nicht bearbeiteten Bereich, Gesichtsähnlichkeit).
- Ergebnis: Ohne LoRA ist das Ergebnis besser als mit der Konsistenz-LoRA (Stärke 0,5, gleiche Auflösung). Abweichung Shirt / Brille (Seed 1, 2): ohne LoRA 4,6 und 7,7 / 5,6 und 6,5, mit LoRA (c) 9,0 und 14,1 / 8,8 und 12,9. Gesichtsähnlichkeit Shirt ohne / mit LoRA: 0,88 und 0,89 / 0,87 und 0,88; Sonnenbrille: 0,61 und 0,67 / 0,51 und 0,51. Sichtprobe am Kontaktbogen (oben ohne, unten mit LoRA): beide Varianten setzen die Edits sauber um und halten den Rahmen; ohne LoRA ist das Rot flächiger und kräftiger, mit LoRA bleibt die verwaschene Stoffstruktur des Originals sichtbar.
- Stärken / Schwächen: Der einzige Vorteil der LoRA ist die erhaltene Stoffwaschung; bei Ausrichtung und Gesichtstreue schneidet sie gleich oder schlechter ab. Nur eine Quelle, zwei Edits, zwei Seeds; die Pixelabweichung ist nur ein grobes Maß.
- Laufzeit / VRAM: 33 bis 51 s je Bild, 8 GB ok.
- Empfehlung: Konsistenz V2 nicht für Edits einsetzen; `flux2_9b.multiref.1` ohne LoRA nutzen. Nur wenn die Stoffwaschung des Originals unbedingt erhalten bleiben soll, mit Stärke 0,5 bei ab ca. 1088x1456 probieren.
- Belege: `Bilder/Data/enginetest/2026-12-06/cons2-n-{shirt,glasses}-s{1,2}_v01.png`, `cons2_ohne_vs_mit_kontaktbogen.jpg` (obere Zeile ohne LoRA, untere mit Stärke 0,5; Spalten Shirt Seed 1, 2, Brille Seed 1, 2; nicht in Git).

### 2026-12-06 – Klein 9B + Konsistenz-LoRA V2 – Nachtest: Stärke 0,5 und größere Auflösung (T-Shirt rot, Sonnenbrille)
- System: CachyOS
- Setup: wie der Edit-Test vom selben Tag (Quelle `JESSY_ganzkoerper`, `flux2_9b.multiref.1` mit LoRA-Slot, raw_prompt, Seeds 1 und 2, beide Prompts), drei Varianten: (a) 768x1024 mit Stärke 0,5, (b) 1088x1456 mit Stärke 1,0, (c) 1088x1456 mit Stärke 0,5. Gemessen wie zuvor: mittlere Pixelabweichung zur verkleinerten Quelle im nicht bearbeiteten Bereich (als Maß für Verschiebung/Zoom) und Gesichtsähnlichkeit; Sichtprobe am Kontaktbogen.
- Ergebnis: Der Zoom/die Verschiebung hängt an Auflösung und Stärke. Abweichung (Shirt / Sonnenbrille, Seeds 1, 2): (a) 40,6 und 24,1 / 38,4 und 23,2 (Stiefel bei Seed 1 abgeschnitten, bei Seed 2 sichtbar); (b) 17,2 und 20,1 / 16,4 und 18,9; (c) 9,0 und 14,1 / 8,8 und 12,9. Zum Vergleich der frühere Lauf bei 768x1024: ohne LoRA 6,2 bis 7,2, mit LoRA Stärke 1,0 45 bis 50. Gesichtsähnlichkeit Shirt: (a) 0,81 / 0,86, (b) 0,72 / 0,80, (c) 0,87 / 0,88; Sonnenbrille: (a) 0,59 / 0,49, (b) 0,47 / 0,43, (c) 0,51 / 0,51 (ohne LoRA bei 768x1024: Shirt 0,85, Brille 0,54 / 0,57). Sichtprobe: In (b) und (c) stehen beide Stiefel im Bild und der Rahmen bleibt nahe am Original, am besten (c); die verwaschene Stoffstruktur des Shirts bleibt erhalten; Edits (rotes Shirt, Sonnenbrille) in allen Läufen umgesetzt.
- Stärken / Schwächen: Mit Stärke 0,5 und ca. 1,6 MP ist die LoRA für Edits brauchbar, der Rahmen bleibt weitgehend erhalten. Ein Gewinn gegenüber **ohne LoRA** ist nicht belegt: Gesichtsähnlichkeit gleich bis etwas niedriger, der einzige sichtbare Vorteil ist die erhaltene Stoffwaschung. Es fehlt der Vergleich ohne LoRA bei 1088x1456 (die Abweichungen sind erst dann direkt vergleichbar), nur eine Quelle, zwei Edits, zwei Seeds.
- Laufzeit / VRAM: 30 bis 48 s je Bild (1088x1456: 36 bis 48 s), 8 GB ok.
- Empfehlung: Konsistenz V2 nur mit Stärke 0,5 und Ausgabe ab ca. 1088x1456 für Edits nutzen, wenn die Stoffstruktur des Originals erhalten bleiben soll; sonst `flux2_9b.multiref.1` ohne LoRA. Nicht als Standard.
- Belege: `Bilder/Data/enginetest/2026-12-06/cons2-{a,b,c}-{shirt,glasses}-s{1,2}_v01.png`, `cons2_kontaktbogen.jpg` (Zeilen: a Shirt, b Shirt, c Shirt, a Brille, b Brille, c Brille; Spalten Seed 1 und 2; nicht in Git).

### 2026-12-06 – Klein 9B + Konsistenz-LoRA V2 (dx8152) – Edit-Aufgaben am Original (T-Shirt rot, Sonnenbrille), mit und ohne LoRA
- System: CachyOS
- Setup: Studio-API, `flux2_9b.multiref.1` mit LoRA-Slot (`dx8152_flux2_klein9b_consistency_v2`, Stärke 1,0 gegen ohne), Quelle `JESSY_ganzkoerper` (1792x2400, stehend, graue Wand), Ausgabe 768x1024, raw_prompt, Seeds 1 und 2. Prompts: "Change the t-shirt color to red. Keep everything else exactly the same." und "Add black sunglasses to her face. Keep everything else exactly the same." Gemessen: mittlere Pixelabweichung zur auf 768x1024 verkleinerten Quelle in einem Bereich, der nicht bearbeitet werden soll (unter 62 % bzw. 28 % der Bildhöhe), und Gesichtsähnlichkeit (InsightFace). Sichtprobe am Kontaktbogen.
- Ergebnis: nicht empfehlenswert für Bildrahmen-Edits in dieser Form. **Ohne LoRA** bleibt der Bildrahmen erhalten (Abweichung 6,2–7,2 von 255, Stiefel im Bild), Edits sind sauber (rotes Shirt, Sonnenbrille). **Mit LoRA** wird das Bild in allen vier Läufen vergrößert/verschoben (Figur größer, Stiefel abgeschnitten); die Abweichung 45–50 spiegelt diese Verschiebung, nicht den Inhalt, und ist deshalb kein Qualitätsmaß. Gesichtsähnlichkeit ohne / mit LoRA: Shirt 0,85 / 0,83 (Seed 1) und 0,85 / 0,87 (Seed 2); Sonnenbrille 0,54 / 0,49 und 0,57 / 0,43 (die Brille verdeckt die Augen, Werte streuen). Ein Vorteil mit LoRA: Die Stoffwaschung des Originalshirts bleibt erhalten (verwaschenes Rot statt flächiges Rot).
- Stärken / Schwächen: Der erhoffte Nutzen (Bildrahmen treu halten) zeigt sich nicht, im Gegenteil; Textur des Stoffes wird besser übernommen. Nur eine Quelle, zwei Edits, zwei Seeds. Nicht getestet: andere Auflösung als 768x1024 (Verschiebung könnte mit der Auflösung zusammenhängen), Edit ohne Prompt (so nutzt es der Autor laut Karte), andere Quellbilder, Stärke unter 1,0.
- Laufzeit / VRAM: 27–33 s je Bild (erstes 54 s), 8 GB ok.
- Empfehlung: Konsistenz V2 nicht als Standard und nicht für Bildrahmen-Edits einsetzen; bei Bedarf mit Stärke 0,5 und Ausgabe in Quellauflösung nachtesten. Für Edits `flux2_9b.multiref.1` ohne LoRA oder `qwen.segment_swap`/`qwen21.edit_lora` nutzen.
- Belege: `Bilder/Data/enginetest/2026-12-06/cons-{shirt,glasses}-s{1,2}-L{0,1}_v01.png`, `cons_kontaktbogen.jpg` (Spalten: Quelle, Seed 1 ohne/mit, Seed 2 ohne/mit; nicht in Git).

### 2026-12-06 – Klein-Base-9B Pose-Workflow mit weniger Schritten (8, 14, 20 gegen 28)
- System: CachyOS
- Setup: `flux2_9b_base.pose_ref.2` (Pose-LoRA 1,0, CFG 4) mit `STEPS` 8, 14 und 20, verglichen mit dem 28-Schritte-Lauf vom selben Tag (Seed 2). Pose-Maps `JESSY_ganzkoerper` (stehend) und `pose_arme_hoch_v01` (Arme hoch, Beine gespreizt), Referenz `JESSY_ganzkoerper`, 3:4 (768x1024), Prompt "a woman in a sunny park, photo", ComfyUI mit `--lowvram`, `scripts/pose_base_test.py run --steps N`. Gesichtsähnlichkeit gegen die Referenz (InsightFace).
- Ergebnis: brauchbar. Gesichtsähnlichkeit stehend / Arme hoch: 8 Schritte 0,57 / 0,49; 14 Schritte 0,54 / 0,50; 20 Schritte 0,56 / 0,57; 28 Schritte 0,58 / 0,56. Zeit je Bild: 8 Schritte 118–124 s, 14 Schritte 188–190 s, 20 Schritte 268–278 s, 28 Schritte ca. 372 s (rund 13 s je Schritt). Sichtprobe am Kontaktbogen: Pose, Haare, Tattoos, Kleidung, Stiefel und Park in allen acht Bildern gleichwertig, kein sichtbarer Qualitätsabfall bis herunter auf 8 Schritte; bei 8 Schritten sind Tattoo-Linien am Arm etwas gröber. Die Ähnlichkeitswerte streuen im Rahmen der Seed-Streuung (nur 1 Seed, 2 Posen), ein Trend ist nicht belegt; der niedrigste Wert (8 Schritte, Arme hoch, 0,49) ist ein sauberes Bild.
- Stärken / Schwächen: Base mit 8 bis 14 Schritten liefert dieselbe Pose-Treue in einem Drittel bis der Hälfte der Zeit. Aussage nur für zwei Posen, einen Seed, eine Person; Streuung und feine Details (Hände, Tattoos) nicht statistisch geprüft.
- Laufzeit / VRAM: siehe oben; 8 GB ok.
- Empfehlung: Wenn Base gewünscht ist, 14 Schritte als Kompromiss (ca. 190 s), 8 Schritte für Entwürfe (ca. 120 s); 28 bringt hier keinen sichtbaren Vorteil. Distilled (`flux2_9b.pose_ref.2`, 38 s) bleibt Standard. Auf Wunsch des Benutzers wurde der Standardwert `STEPS` im Manifest danach von 28 auf 14 gesetzt.
- Belege: `Bilder/Data/pose_base_2026-12-06/steps{8,14,20}/`, `steps_kontaktbogen.jpg` (Spalten 8/14/20/28 Schritte, oben stehend, unten Arme hoch; nicht in Git).

### 2026-12-06 – Qwen Segment-Swap (qwen.segment_swap) – Neutest: Buch durch Tasse ersetzen
- System: CachyOS
- Setup: Studio-API, `qwen.segment_swap` (Lightning 4 Schritte, Qwen-Edit-2511 Q5_K_M, SAM3.1), Bild 1 = Szene (Klein-9B-Bild "Jessy liest auf Parkbank", Buch in der Hand), Bild 2 = Ersatzobjekt (rote Keramiktasse, erzeugt mit `flux2.text_to_image`), `SEGMENT` = "book", Prompt "Replace the book with the red coffee mug from image 2. Keep everything else unchanged." (raw_prompt), Seeds 1 und 2, 16:9. Die beiden Testbilder liegen als `TEST_szene_buch.png` in `Bilder/orte/` und `TEST_tasse_rot.png` in `Bilder/requsiten/` (neu angelegt, nichts überschrieben).
- Ergebnis: gut. In beiden Läufen ist das Buch durch die rote Tasse ersetzt, die Hände halten sie natürlich, Figur, Haare, Kleidung, Tattoos, Bank und Hintergrund sind auf Sicht unverändert (nur der Maskenbereich ändert sich). Seed 1: Tasse ohne sichtbaren Henkel (gedreht), leerer dunkelroter Innenraum; Seed 2: Tasse mit Henkel und Kaffee. Hände leicht weich, Finger sauber. Der Test vom 2026-12-01 (Ergebnis unbrauchbar) war falsch aufgesetzt und gilt nicht mehr.
- Stärken / Schwächen: Das Ausgabebild hat 1360x768 statt der 1280x720 der Quelle (Workflow skaliert auf ca. 1 MP), ein Pixelvergleich außerhalb der Maske ist deshalb nicht direkt möglich und wurde nicht gemacht. Das Ersatzobjekt hatte zwei Henkel; die Tasse im Ergebnis hat einen, die Form wird also nicht exakt übernommen. Nur ein Szenenbild, ein Objekt, zwei Seeds.
- Laufzeit / VRAM: 117 s (mit Modellladen) und 45 s, 8 GB ok.
- Empfehlung: einsetzen für Objektaustausch in fertigen Bildern; Objektform nicht als exakt annehmen.
- Belege: `Bilder/Data/enginetest/2026-12-06/segswap-{1,2}_v01.png`, `segswap_kontaktbogen.jpg`, `swap-objekt-tasse_v01.png` (nicht in Git).

### 2026-12-06 – Klein 9B mit 2 Referenzen: Ganzkörper-Prompt, Schuhe und Füße (4 Seeds)
- System: CachyOS
- Setup: Studio-API, `flux2_9b.multiref.2`, Referenzen `JESSY_portrait` und `JESSY_ganzkoerper`, Format 9:16 (720x1280), Seeds 11, 22, 33, 44. Prompt: "Full body shot, she stands on a path in an autumn park, both feet and boots fully visible in the frame, photo." Sichtprüfung am Kontaktbogen und an vergrößerten Stiefel-Ausschnitten (380x280 je Bild). Gesichtsähnlichkeit nicht gemessen (kleine Gesichter).
- Ergebnis: gut. In allen vier Bildern steht die Figur frontal und vollständig im Bild; beide Stiefel sind vorhanden, ein Paar, schwarz mit Schnürung, Gummisohle und Schaft, Standfläche und Schatten stimmig. Kleidung wie die Referenz (schwarzes Shirt, Cargohose mit Bündchen), Arm-Tattoos und Halsmotte bei allen sichtbar, Haare und Gesicht erkennbar. Keine Anatomiefehler an Armen, Händen, Beinen oder Füßen.
- Stärken / Schwächen: Das früher vermerkte Schuh-/Anatomie-Detail tritt bei 2 Referenzen nicht auf. Kleinigkeiten: Die Schnürung ist im Vergrößern weich und von Bild zu Bild leicht verschieden gebunden (Seed 11: Schleife links, rechts anders); die Stiefel entsprechen im Typ der Referenz, nicht im Detail (Nähte, Logo nicht prüfbar). Alle vier Posen sind fast gleich (steife Frontalstellung); Pose-Vielfalt müsste per Prompt gesteuert werden.
- Laufzeit / VRAM: 36 s je Bild (erstes 48 s mit Modellladen), 8 GB ok.
- Empfehlung: Klein 9B ist für Ganzkörper mit Schuhen bei 2 Referenzen nutzbar; Schuhdetails (Schnürung, Logo) nicht als exakt annehmen.
- Belege: `Bilder/Data/enginetest/2026-12-06/shoe9b-{11,22,33,44}_v01.png`, `shoe9b_kontaktbogen.jpg` (nicht in Git).

### 2026-12-06 – Klein 9B mit 2 Referenzen: Streuung über 4 weitere Seeds (Anatomie, Schuh, Gesichtsähnlichkeit)
- System: CachyOS
- Setup: Studio-API, Workflow `flux2_9b.multiref.2`, Referenzen `JESSY_portrait` und `JESSY_ganzkoerper` (Jessy Fraser), 16:9 1280x720, Szene wie im Engine-Durchlauf (Parkbank, Buch, Herbst), Seeds 11, 22, 33, 44. Gesichtsähnlichkeit gegen `JESSY_portrait` (InsightFace). Sichtprüfung am Kontaktbogen.
- Ergebnis: gut. Gesichtsähnlichkeit 0,45 / 0,59 / 0,50 / 0,56 (Mittel 0,52; Seed 4242 aus dem Durchlauf: 0,56). Sichtprobe: in allen vier Bildern Haare, Kleidung (schwarzes Shirt, Cargohose), Arm-Tattoos und Buch stimmig, keine Anatomiefehler an Händen, Beinen oder Armen, Sitzhaltung plausibel (zweimal übergeschlagenes Bein). Das Schuh-Detail lässt sich nur eingeschränkt prüfen: in Seed 22 und 33 sind die Füße nicht im Bild, in Seed 11 und 44 sind sie klein oder angeschnitten; nichts Auffälliges. Brust- und Halstattoo schwanken zwischen den Seeds (deutlich in 22, kaum sichtbar in 33). Seed 11 hat mit 0,45 die niedrigste Ähnlichkeit (Kopf stark geneigt, Gesicht von der Seite).
- Stärken / Schwächen: Der Verdacht aus dem Engine-Durchlauf (Schuh/Anatomie) bestätigt sich über 5 Seeds nicht. Brust-/Halstattoos werden nicht zuverlässig übernommen. Nur ein Prompt, nur Jessy.
- Laufzeit / VRAM: 36 s je Bild (erstes 48 s mit Modellladen), 8 GB ok.
- Empfehlung: Klein 9B mit 2 Referenzen ohne Einschränkung nutzbar; bei Bedarf an Tattoo-Treue Seeds vergleichen oder Qwen nehmen. Ein Ganzkörper-Prompt mit sichtbaren Füßen wäre der nächste Test für den Schuh.
- Belege: `Bilder/Data/enginetest/2026-12-06/seed9b-{11,22,33,44}_v01.png`, `seeds9b_kontaktbogen.jpg` (nicht in Git).

### 2026-12-06 – Klein 9B mit 1 und 2 Referenzen: Sichtprüfung auf Anatomie und Schuh (Nachprüfung zum Engine-Durchlauf)
- System: CachyOS
- Setup: Keine neue Erzeugung. Die zwei Bilder `flux2_9b-multiref-1_v01.png` und `flux2_9b-multiref-2_v01.png` aus `Bilder/Data/enginetest/2026-12-06/` (Seed 4242, Jessy Fraser, Parkbank) in voller Größe angesehen, bei 2 Referenzen Beine, Schuh und Hände vergrößert (Ausschnitt 920x280).
- Ergebnis: kein Fehler gefunden. Schuh sauber (Schnürung, Zunge, Logo-Plakette, Sohle), Hände mit Ringen und Buch stimmig, Tattoos an Arm und Brust durchgehend, Haare und Kleidung wie die Referenz, Pose (übergeschlagenes Bein) plausibel. Auffällig nur: Bei 2 Referenzen ist das Bein sehr lang im Bild und der Bankrahmen links wirkt wie eine zweite Bank im Hintergrund; bei 1 Referenz wird das Buchcover mit einer kleinen Frauenillustration gerendert. Beides kein Anatomiefehler.
- Stärken / Schwächen: Der Verdacht aus dem Engine-Durchlauf bestätigt sich nicht. Aussage nur für ein Bild je Variante, Seed 4242; Streuung über Seeds nicht geprüft.
- Empfehlung: Klein 9B bleibt ohne Einschränkung nutzbar. Bei Bedarf 3 bis 4 weitere Seeds mit 2 Referenzen erzeugen (je ca. 45 s), um die Fehlerrate zu schätzen.
- Belege: `Bilder/Data/enginetest/2026-12-06/flux2_9b-multiref-2_v01.png`.

### 2026-12-06 – Verkettung Foto -> Pose-Map -> flux2_9b.pose_ref.2 ueber die Oberflaeche
- System: CachyOS, Studio-ComfyUI (venv-cu130-t214, `--preview-method auto`, ueber die Studio-API gestartet), RTX 3060 Ti 8 GB
- Setup: Pose-Quelle JESSY_ganzkoerper (Foto), Referenz JESSY_portrait (Bild 2), Szene "a woman standing in a sunny park, natural photo", 9:16 (720x1280), Seed zufaellig, 1 Bild
- Ergebnis: gut, funktional. Pose-Map entsteht automatisch (`pose.extract.1`), das Bild folgt der Stehpose, Person erkennbar; Gesamtzeit 46 s (Pose-Schritt plus 4-Schritt-Erzeugung, 42 s laut Protokoll). Foto ohne Person (synthetische Wiese): Abbruch nach 5 s mit klarer Meldung, leere Pose-Map bleibt gespeichert. Gesichtsmetrik nicht gemessen.
- Schwaechen / Fund: Beim ersten Versuch fehlte `DWPreprocessor`, weil `ComfyProcess` die alte `venv` startete (ohne matplotlib); behoben, Start bevorzugt jetzt `venv-cu130-t214`. Nur 1 Lauf je Fall, nur Stehpose.
- Empfehlung: Verkettung fuer Pose-Workflows nutzen; weiter nur distilled als Standard.
- Belege: `Bilder/Data/default/2026-12-06/scene_v04.png`, `scene_posemap_v01.png`, `scene_posemap_v02.png` (leer)

### 2026-12-06 – Pose-Map aus Foto (DWPose) + Pose-LoRA: distilled Q8 gegen Klein-Base-9B Q8 – 3 Posen x 2 Seeds
- System: CachyOS, Studio-ComfyUI (`--lowvram`, venv-cu130-t214, Torch 2.14), RTX 3060 Ti 8 GB
- Setup: neu installiert (Freigabe des Benutzers 2026-12-06): Custom Node `comfyui_controlnet_aux` (Commit c2655d2, Apache-2.0), DWPose-TorchScript `yolox_l.torchscript.pt` (218 MB) + `dw-ll_ucoco_384_bs5.torchscript.pt` (135 MB), SHA-256 geprueft, kein onnxruntime; Klein-Base-9B `flux-2-klein-base-9b-Q8_0.gguf` (unsloth, 9,98 GB, SHA-256 geprueft, FLUX Non-Commercial). Neue Workflows `pose.extract.1` (nur Koerper, 1024 px), `flux2_9b_base.pose_ref.2` (28 Schritte, CFG 4, Pose-LoRA 1,0) neben `flux2_9b.pose_ref.2` (4 Schritte, CFG 1). Pose-Maps aus Fotos: JESSY_ganzkoerper (stehend), Bank-Bild (sitzend), Arme-hoch-Bild (beide aus frueheren Tests); Referenz JESSY_ganzkoerper, 3:4, Prompt "a woman in a sunny park, photo", Seeds 1/2, `scripts/pose_base_test.py`.
- Ergebnis: brauchbar, beide Modelle folgen den echten Pose-Maps. Gesichtsaehnlichkeit (je 6 Bilder) distilled 0,72 / 0,57 / 0,52 / 0,59 / 0,58 / 0,62 (Mittel 0,60), Base 0,54 / 0,58 / 0,56 / 0,52 / 0,36 / 0,55 (Mittel 0,52). Sichtprobe: Sitzen auf der Bank und Arme hoch/Beine gespreizt klappen in allen 12 Bildern, Haare, Tattoos und Kleidung bleiben; Base haelt die Stehpose strenger (beide Seeds Arme haengend, distilled Seed 2 Hand an der Huefte). Der niedrigste Wert (Base, Arme hoch, Seed 1: 0,36) ist ein sauberes Bild, die Metrik misst das kleine, leicht schraeg gehaltene Gesicht schlecht.
- Staerken / Schwaechen: DWPose-Extraktion fehlerfrei in wenigen Sekunden auf der GPU; eine Aufnahme ohne Person (Landschaft) liefert eine leere Map (Pose-Workflow dann sinnlos; Studio prueft das noch nicht). Base ist auf 8 GB lauffaehig, aber **ca. 10x langsamer**; keine bessere Gesichtstreue; nur eine Person, ein Referenzbild, nur Koerper (keine Haende/Gesicht), 6 Bilder je Modell, keine Statistik. Nicht getestet: weniger Schritte bei Base (Standard 28 statt ca. 50 laut Autor), liegende Posen, Mehrpersonen, Kombination mit anderen LoRAs.
- Laufzeit / VRAM: distilled 38 s je Bild, Base 364-372 s je Bild (28 Schritte, CFG 4, zwei Durchgaenge je Schritt; erstes Bild inkl. Modellladen 358 s); 8 GB mit `--lowvram` ok.
- Empfehlung: Pose-Map-Schritt (`pose.extract.1`) einsetzen. Als Standard `flux2_9b.pose_ref.2` (distilled) nutzen; `flux2_9b_base.pose_ref.2` nur, wenn die Pose streng sitzen muss und die Wartezeit egal ist. Beide bleiben experimentell.
- Belege: `Bilder/Data/pose_base_2026-12-06/` (maps/, dist/, base/, `kontaktbogen_distilled_oben_base_unten.png`, results.json; nicht in Git).

### 2026-12-06 – Klein 9B + Reference-Pose-LoRA (thedeoxen, `refcontrol_v2_poses`) – Workflow `flux2_9b.pose_ref.2` mit selbstgezeichneter Pose-Map
- System: CachyOS, Studio-ComfyUI (`--lowvram`), RTX 3060 Ti 8 GB
- Setup: neuer Workflow `flux2_9b.pose_ref.2` (Bild 1 = Pose-Map, Bild 2 = Referenz Jessy-Ganzkoerper, Klein 9B distilled Q8, 4 Schritte, Pose-LoRA Staerke 1,0, Trigger "apply pose from image 1 with reference from image 2." fest im Prompt, danach "a woman standing in a sunny park, photo" bzw. "a woman with raised arms in a sunny park, photo"), 3:4, Seeds 1 und 2. Pose-Maps selbst mit Pillow gezeichnet (OpenPose-aehnliches Farbskelett auf Schwarz): stehend (Arme haengend) und "Arme hoch, Beine gespreizt". Keine echte OpenPose-Vorverarbeitung, **keine Klein-Base-9B** (nicht installiert).
- Ergebnis: brauchbar (technisch getestet). Arme-hoch-Skelett wird in beiden Seeds klar uebernommen (Arme gestreckt nach oben, Beine gespreizt); Person bleibt erkennbar (Haare, Tattoos, Kleidung). Gesichtsaehnlichkeit stehend 0,56 / 0,54, Arme hoch 0,40 / 0,52. Stehend-Skelett: Seed 2 folgt (Arme haengend), Seed 1 legt eine Hand an die Huefte (Pose nicht strikt), die Referenz steht selbst, daher kein Beweis fuer Pose-Treue.
- Stärken / Schwächen: laeuft auf distilled Q8 trotz Training auf Base (Autor: "etwas schlechtere Qualitaet"). Schwaechen: nur 2 Posen x 2 Seeds, 1 Person, einfaches Strichskelett ohne Haende/Gesicht, keine Vergleichsmessung ohne LoRA, Finger bei erhobenen Armen nicht genau geprueft. Nicht getestet: echte OpenPose-Maps, sitzende/liegende Posen, Mehrpersonen, Klein-Base, Kombination mit Konsistenz-LoRA.
- Laufzeit / VRAM: 36-40 s je Bild (8 GB, `--lowvram`).
- Empfehlung: als experimentellen Workflow behalten; fuer den Alltag fehlt ein Pose-Map-Schritt (Vorschlag: ComfyUI-Node "comfyui_controlnet_aux" mit OpenPose-Preprocessor oder DWPose, **Installation nur nach Freigabe des Benutzers**; bis dahin Pose-Map als Bilddatei in den Referenzordner legen).
- Belege: `Bilder/Data/lora_tests_2026-12-06/pose/` (Pose-Maps, Bilder, Kontaktboegen; nicht in Git).

### 2026-12-06 – LoRA-Auswahl (LORAS-Slot): Klein 9B mit Referenz, ohne / einzeln / zwei LoRAs gleichzeitig – Pilot mit Gesichtsmetrik
- System: CachyOS, Studio-ComfyUI (`--lowvram`), RTX 3060 Ti 8 GB
- Setup: `scripts/lora_pilot_test.py` ueber die Studio-Engine, Workflow `flux2_9b.multiref.1` (fest RealSkin + HighDetail je 0,7) mit LoRA-Slot, Referenz Jessy-Ganzkoerper, Prompt "The woman sits on a wooden bench in an autumn park and reads a book. Keep her face, hair, tattoos and clothing.", 3:4, Seeds 1 und 2. Bedingungen: A ohne Slot-LoRA, B Konsistenz-V2 1,0, C UltraReal V5 Pro 0,6, D beide gleichzeitig (Kette Konsistenz -> UltraReal). Protokoll `meta["loras"]` je Bild geprueft (Reihenfolge, Quelle workflow/user, Hash).
- Ergebnis: Kette und Protokoll arbeiten wie vorgesehen (3 bzw. 4 LoRAs in der Reihenfolge workflow, workflow, user, user). Gesichtsaehnlichkeit (Seed 1 / Seed 2, Mittel): A 0,47 / 0,55 (0,51); B 0,39 / 0,32 (0,35); C 0,50 / 0,45 (0,48); D 0,40 / 0,52 (0,46). Sichtprobe: alle acht Bilder sauber (Haare, Tattoos, Kleidung, Szene richtig); bei B Seed 2 traegt die Figur eine Sonnenbrille (erklaert den niedrigsten Wert, Metrik misst verdeckte Augen schlecht). Laufzeit 26-30 s je Bild (A Seed 1 56 s mit Modellladen).
- Stärken / Schwächen: zwei gleichzeitige LoRAs laufen auf 8 GB ohne Mehrzeit und ohne Fehler. Kein Gewinn der Zusatz-LoRAs bei der Gesichtstreue; die Konsistenz-LoRA verschlechtert sie hier eher (bestaetigt 2026-12-06, Eintrag unten), nur 2 Seeds, kleine Stichprobe, Unterschiede teils im Streubereich (A allein 0,47 bis 0,55). Zusaetzlich ueber die Oberflaeche (`flux2_9b.lora_t2i.0`, STRENGTH 0, Dever Arcane 0,7 + Devil May Cry 0,5, Trigger per Knopf eingefuegt, 28 s): Mischstil Arcane/Anime wirkt, Protokoll mit beiden LoRAs und Hashes.
- Empfehlung: LoRA-Slot fuer Stil-LoRAs einsetzen; Konsistenz-LoRA nicht als Standard. Weitere Seeds noetig, bevor Aussagen ueber Detail-LoRAs getroffen werden.
- Belege: `Bilder/Data/lora_tests_2026-12-06/pilot/` (`pilot.json`, Kontaktbogen: Spalten A-D, Zeilen Seed 1/2), `Bilder/Data/default/2026-12-06/scene_v03.png` (Oberflaechenlauf).

### 2026-12-06 – Klein 9B + Konsistenz-LoRA V2 (dx8152) – Szene aus Ganzkoerper-Referenz, mit und ohne LoRA
- System: CachyOS
- Setup: Workflow-Vorlage `flux2_9b.style_pulpkhor.1` mit getauschter LoRA (`scripts/lora_consistency_test.py`), Klein 9B Q8, 4 Schritte, 768x1152, Staerke 0 gegen 1,0, Seeds 1 und 2, Referenz `JESSY_ganzkoerper`, Prompt "The woman sits on a wooden bench in an autumn park and reads a book. Keep her face, hair, tattoos and clothing." LoRA `Flux2-Klein-9B-consistency-V2` (331 MB, Apache-2.0 laut Karte), Download mit Freigabe des Benutzers.
- Ergebnis: brauchbar, aber kein Gewinn messbar. Gesichtsaehnlichkeit ohne/mit LoRA: Seed 1 0,447 / 0,466, Seed 2 0,531 / 0,477 (Mittel 0,49 / 0,47). Sichtprobe: alle vier Bilder sauber (Haare, Tattoos, Kleidung, Szene richtig); kein sichtbarer Unterschied. Das Gesicht blickt in allen Bildern zum Buch (Metrik dadurch niedriger).
- Stärken / Schwächen: Klein 9B haelt die Person auch ohne LoRA gut; die LoRA zielt laut Autor auf Edit ohne Prompt (Bildbearbeitung am Original), nicht auf Szenenwechsel. Nur 1 Person, 2 Seeds. Nicht getestet: Edit-Aufgaben am Bildrahmen (Farbstich, Details), Kombination mit HighDetail/RealSkin.
- Laufzeit / VRAM: 16-34 s je Bild (erstes mit Modellladen), 8 GB ok.
- Empfehlung: nicht als Standard; im Katalog als "getestet, kein Nutzen bei Szenenwechsel" fuehren. Fuer Bildrahmen-Edits eigener Test noetig.
- Belege: `Bilder/Data/lora_tests_2026-12-06/consistency/` (Bilder, Kontaktbogen, JSON; nicht in Git).

### 2026-12-06 – Klein 9B Reference-Pose-LoRA (thedeoxen) und Qwen 2511 AnyLight – nicht getestet (Voraussetzungen fehlen)
- System: CachyOS
- Setup: LoRAs geladen (`refcontrol_v2_poses` 166 MB, `QIE-2511-AnyLight_` 295 MB, beide Apache-2.0 laut Karte), nur Modellkarten gelesen.
- Ergebnis: nicht getestet. **Pose:** braucht eine Pose-Skelett-Map als Bild 1 (Trigger "apply pose from image 1 with reference from image 2") und ist auf Klein-**Base**-9B trainiert; Studio hat keinen Pose-Vorverarbeiter und nur Klein 9B distilled Q8. **AnyLight:** braucht (1) ein mit der Material-Preview-LoRA vorbereitetes Bild und (2) ein Blender-Rendering eines 3D-Modells (Trellis2/Hunyuan) mit dem gewuenschten Licht; Autor: andere Bildstile nicht unterstuetzt, Pinup-Kompositionen, empfohlen 8-Schritt-Lightning und 1080p.
- Empfehlung: zurueckstellen. AnyLight passt nicht zum Studio-Ablauf (3D-Zwischenschritt); Pose erst, wenn ein Pose-Map-Schritt (z. B. OpenPose-Node, Freigabe noetig) und Klein Base gewuenscht sind. Dateien liegen ungenutzt in `loras/`.

### 2026-12-06 – Oberflaechen-Test mit 3 Referenzen: Qwen (qwen.multiref.3), Referenzauswahl, Rollen, Prompt-Vorschau
- System: CachyOS
- Setup: Browser-Pane, Seite Erzeugen; Referenzen ueber den Auswahldialog (JESSY_ganzkoerper, JESSY_portrait, JESSY_profil, alle Rolle Charakter), Workflow automatisch, 16:9 1280x720, 1 Bild, Seed zufaellig. Szene "woman stands on a rooftop terrace at dusk, city lights behind her, looking over her shoulder, photo".
- Ergebnis: gut. Auswahl mit Nummerierung (Bild 1 bis 3), Prompt-Vorschau zeigt `qwen.multiref.3` und warnt ("Ab 3 Figuren vermischt Qwen Merkmale"), Lauf 78 s, Gesichtsaehnlichkeit 0,67 zu `JESSY_portrait`. Sichtprobe: Figur und Szene stimmen, Brust-Tattoos nur ungefaehr getroffen.
- Stärken / Schwächen: Ein Bild, ein Seed, Eindruck. Mehrere Rollen (Outfit, Ort, Objekt) und andere Engines ueber die Oberflaeche nicht einzeln geklickt; per API am 2026-12-01 (Nachttest, siehe unten) getestet.
- Laufzeit / VRAM: 78 s auf RTX 3060 Ti 8 GB (inkl. Modellladen).
- Empfehlung: Mehrfachreferenz-Weg der Oberflaeche ist einsatzfaehig.
- Belege: `Bilder/Data/default/2026-12-06/scene_v02.png`

### 2026-12-06 – Engine-Durchlauf ueber die Studio-API: Qwen, Klein 4B/9B, H3 Image, Krea 2, Qwen 2.1 (Phase-3-Abnahme)
- System: CachyOS
- Setup: Studio-API (`/api/generate`, derselbe Weg wie die Oberflaeche), ComfyUI ueber die API gestartet; Seed 4242, 16:9 Standard (1280x720), Szene "sits on a bench in a park in autumn, reading a book, soft daylight, photo". Referenzen: erfundene Figur Jessy Fraser (`JESSY_portrait`, `JESSY_ganzkoerper`, `JESSY_profil`), Rolle character. Gesichtsaehnlichkeit gegen `JESSY_portrait` (InsightFace, Kosinus). Skript im Sitzungs-Scratchpad, nicht im Repo.
- Ergebnis: alle 10 Laeufe ohne Fehler. Zeit / Aehnlichkeit: qwen.multiref.1 60 s / 0,62; qwen.multiref.2 57 s / 0,61; flux2_9b.text_to_image 36 s / 0,18 (Kontrolle ohne Referenz: andere Person); flux2_9b.multiref.1 36 s / 0,50; flux2_9b.multiref.2 45 s / 0,56; flux2.multiref.2 (4B) 27 s / 0,47; h3image.multiref.1 96 s / 0,59; h3image.multiref.2 120 s / 0,43; krea2.identity_edit.2 117 s / 0,55; qwen21.edit_lora.1 153 s / 0,91.
- Stärken / Schwächen: Sichtprüfung: Alle Referenz-Workflows treffen Haare, Tattoos und Typ erkennbar, Szene (Bank, Herbstpark, Buch) stets umgesetzt. Qwen liefert die hoechste Aehnlichkeit bei den Szenen. Klein 4B ist am schnellsten, etwas weicher. Klein 9B hat bei 2 Referenzen ein Anatomie-/Schuh-Detail, das genauer zu pruefen ist. H3 mit 2 Referenzen niedrigere Aehnlichkeit (0,43), Gesicht groesser im Bild. Qwen 2.1 edit_lora: 0,91 ist ein Beinahe-Nachbau der Referenz (Halbportrait, Pose kaum veraendert), nicht als Szenentreue zu werten. Nicht gemessen: 3 bis 9 Referenzen, Outfit-/Objekt-Workflows, SeedVR2, Person-Swap, Seed-Streuung (je ein Bild pro Workflow).
- Laufzeit / VRAM: RTX 3060 Ti 8 GB, Zeiten inkl. Modellladen beim Modellwechsel.
- Empfehlung: Qwen fuer Referenztreue, Klein 4B fuer schnelle Entwuerfe, H3 fuer Szene mit Ort, Krea 2 Identity Edit mit Portrait + Profil brauchbar. Einzelbild-Eindruck, keine Statistik.
- Belege: `Bilder/Data/enginetest/2026-12-06/` (10 Bilder)

### 2026-12-06 – Phase-3-Abnahmetest ueber die Oberflaeche: FLUX.2 Klein 4B/9B, Abbrechen, ComfyUI Start/Stopp
- System: CachyOS
- Setup: Studio ueber `scripts/linux/start.sh`, ComfyUI 0.46.0 (Studio-Installation) ueber den Knopf "ComfyUI starten" gestartet und ueber "ComfyUI beenden" beendet; Browser-Pane, Seite Erzeugen. (1) `flux2.text_to_image`, 1 Bild, 16:9 1280x720, ohne Referenz, Szene "wooden fishing boat on a calm lake at sunrise, mist". (2) `flux2_9b.text_to_image`, 3 Bilder, nach ca. 10 s ueber "Auftrag abbrechen" abgebrochen.
- Ergebnis: gut. (1) Bild nach 18 s, sauberes Foto, als "ungeprueft" in Galerie/Detail; Live-Vorschau mit Schritt 3 von 4 sichtbar. (2) Abbruch mit Rueckfrage, ComfyUI-Queue danach leer (0 laufend, 0 wartend), Konsole zeigt "Processing interrupted", Oberflaeche meldet "abgebrochen". ComfyUI-Start dauerte ca. 14 s bis zur Antwort, Beenden gab den Port 8188 frei.
- Stärken / Schwächen: Fortschritt, Live-Vorschau, Abbrechen, Konsole, Start/Stopp funktionieren mit echtem ComfyUI. Nicht geprueft: 9B-Ergebnisbild (abgebrochen), Mehrfachreferenzen, H3, Outfit-/Objekt-Workflows, Windows.
- Laufzeit / VRAM: Klein 4B 18 s fuer ein 1280x720-Bild inkl. Modellladen.
- Empfehlung: Oberflaeche fuer Erzeugen, Abbrechen und ComfyUI-Steuerung ist einsatzfaehig.
- Belege: `Bilder/Data/default/2026-12-06/scene_v01.png`

### 2026-12-02 – Windows-Funktionstest: FLUX.2 Klein 4B, RIFE + RTX VSR
- System: Windows 11
- Setup: Studio-ComfyUI 0.46.0 (Torch 2.11.0+cu128), RTX 3060 Ti 8 GB. (1) `flux2.text_to_image` 768x432, Seed 1, "a red wooden chair in an empty white studio". (2) 5 gleiche Bilder -> RIFE VFI (rife49, x2) -> RTXVideoSuperResolution (x2, ULTRA).
- Ergebnis: (1) gut, sauberes Bild. (2) laeuft, 9 Bilder in 1536x864.
- Stärken / Schwächen: nur Funktionsnachweis; (2) mit Standbild, Bewegungsqualitaet nicht beurteilt.
- Laufzeit / VRAM: (1) 152 s inkl. erstem Laden vom NAS; (2) 4 s. VRAM nicht gemessen.
- Empfehlung: Nodes unter Windows nutzbar; Video-Workflows noch einzeln testen.
- Belege: nur temporaer, nicht im Repo.

### 2026-12-01 – Kinder-/Jugend-Modus: alle Editor-Schritte live (Illustration und Foto-Stil)
- System: CachyOS
- Setup: Erfundene Testfiguren im Studio (Scratch-Server): Lena (Maedchen 9, Aquarell-Illustration), Ben (Junge 8, Foto-Stil), Mia (Maedchen 7, Foto-Stil). Schritte ueber die Studio-API wie in der Oberflaeche: Ausdruecke (`h3.charsheet_closeups.2`), Close-ups, Hochskalieren (`seedvr2.upscale.1`), Ref2Video-Clip (`h3.ref2video.3`, Turbo, 22 Bilder, Prompt je Stil, Handlung "waves at the camera and smiles"), "Mehr davon" (`krea2.identity_edit.2`, kindgerechte Anweisung), Gesichts-Korrektur am Einzelbild und am Clip (`flux2_9b.multiref.2`), Export. Alle Workflows `youth_safe` und `youth_only`.
- Ergebnis: gut. Alle Ergebnisbilder und Clip-Einzelbilder angesehen: unauffaellige, vollstaendig bekleidete Figuren, einheitlich ueber alle Ansichten; Ausdruecke deutlich unterscheidbar (ruhig, lachend, ueberrascht, veraergert); Clips: der Junge (Foto, 1152x640, 141 s) und das Maedchen (Illustration, 640x352, 63 s) winken wie verlangt und bleiben ihrer Vorlage treu; "Mehr davon" (2 Bilder, 295 s): dieselbe Figur in anderer Haltung; Hochskalieren (Lena Close-up 768 -> 1536 in 13 s, Bens Foto 960x1280 -> 1920x2560 in 19 s): schaerfer, Figur und Farben bleiben. Gesichts-Korrektur am Clip: Aehnlichkeit 0,475 -> 0,883, natuerlich, 682 s fuer 22 Bilder (31 s je Bild); am Einzelbild mit dem Close-up als Referenz 0,466 -> 0,883 (52 s).
- Stärken / Schwächen: Gefunden und behoben: (1) Die Einzelbild-Korrektur waehlte automatisch das Ganzkoerperfoto als Referenz und lieferte ein verzerrtes Gesicht (kein Gesicht mehr erkennbar, ohne Warnung). Jetzt: nur Portraets (ein einzelnes Gesicht mit mindestens 15 % der Bildbreite) oder das Gesichts-Close-up des Editors als Referenz, sonst klare Fehlermeldung; Warnung bei nicht erkanntem Gesicht im Ergebnis und bei bewusst gewaehlter Nicht-Portraet-Referenz. (2) Bei Illustrationen erkennt InsightFace keine Gesichter: Gesichts-Korrektur nur im Foto-Stil (klare Meldung, Knopf ausgeblendet). Nicht geprueft: Clips mit 56 Bildern, Windows.
- Laufzeit / VRAM: Ausdruecke 411 bis 555 s, Close-ups 537 s, Clip 63 bis 141 s, Mehr davon 295 s, Runde ca. 150 s (RTX 3060 Ti, 8 GB), kein Speicherfehler.
- Empfehlung: einsetzen fuer Kinder-/Jugend-Figuren; Gesichts-Korrektur nur im Foto-Stil und mit Portraet-Referenz; jedes Ergebnis weiter selbst pruefen und freigeben.
- Belege: lokal Scratch-Daten im Sitzungsordner (nicht im Repo).

### 2026-12-01 – Gesichts-Korrektur Bild fuer Bild an einem Ref2Video-Clip (Klein 9B, `flux2_9b.multiref.2`)
- System: CachyOS
- Setup: Testskript `scripts/clip_face_fix_test.py` und Studio-Auftrag `/api/clips/face-fix` (Modul `clip_face_fix.py`): Clip mit ffmpeg in Bilder zerlegen, je Bild das groesste Gesicht wie bei der Einzelbild-Korrektur (`face_fix`) neu zeichnen (Ausschnitt 2,6x Gesichtsgroesse, Klein 9B, feste Seed 42, Referenz = Gesichts-Close-up vorn als Quadrat 768x768, weich zurueckblenden, Farbangleich), wieder zu h264 zusammensetzen. Clip: `C_5refs_1152` (22 Bilder, 1152x640, Gesicht ca. 70 px, Ref2Video-Test vom selben Tag). Erster Versuch mit dem Ganzkoerperfoto als Referenz: schlecht (Aehnlichkeit 0,37 -> 0,07), Referenz muss ein Portraet sein.
- Ergebnis: gut. Aehnlichkeit zum Portraet je Bild im Mittel 0,49 -> 0,91 (Streuung der Werte nach der Korrektur 0,009, kleinster 0,89), Flackern im Gesichtsausschnitt unveraendert (mittlere Bildaenderung zwischen Nachbarbildern 5,80 -> 5,88, Maximum 10,6 -> 11,4); im Vergleich der Einzelbilder wirken Gesicht, Haut und Naht natuerlich. Studio-Durchlauf mit einem 6-Bilder-Clip: Ergebnis als neuer, ungepruefter Eintrag mit Clip, Aehnlichkeit 0,493 -> 0,892.
- Stärken / Schwächen: macht ein klein gerendertes Gesicht deutlich aehnlicher, ohne sichtbares Flackern. Teuer: ca. 31 bis 33 s je Bild (22 Bilder ca. 11,5 Minuten, 56 Bilder ca. 30 Minuten; begrenzt auf 60 Bilder). Die Aehnlichkeit wird gegen dasselbe Portrait gemessen, mit dem korrigiert wurde, der Wert zeigt also vor allem, dass das Gesicht der Referenz entspricht, nicht dass der Ausdruck passt. Ausdruck und Kopfhaltung bleiben vom Clip. Gesicht am oberen Bildrand (Ausschnitt abgeschnitten) ging im Test gut. Nur ein Gesicht je Bild (das groesste).
- Laufzeit / VRAM: ca. 31 s je Bild auf der RTX 3060 Ti (8 GB), kein Speicherfehler.
- Empfehlung: einsetzen fuer Clips, bei denen die Gesichtstreue nach dem Ref2Video-Lauf zu gering ist (Gesichtswert unter ca. 0,45); Portraet-Referenz (Close-up) verwenden, nie ein Ganzkoerperbild; Ergebnis immer pruefen, Freigabe nur per Klick. Gesperrt fuer Kinder-/Jugend-Karten. Braucht ffmpeg und ffprobe.
- Belege: lokal `Bilder/Data/r2v_test/`, Scratch-Ausgabe im Sitzungsordner (nicht im Repo).

### 2026-12-02 – Andere Kleidung aus erstellten Referenzen: Bild (vier Verfahren) und Video (zwei Wege)
- System: CachyOS; `scripts/outfit_tests.py`, `scripts/outfit_video_job.py` ueber das Studio (Port 8766), Seed 7 (Bild), 11 und 21 (Video). Outfit-Referenzen selbst erzeugt (Flux 2 Klein 9B, "ghost mannequin product photo ... no person", je 2 Varianten): Anzug (marineblau, Krawatte), Sommerkleid (geblumt, Sandalen), Trainingsanzug (rot, weisse Streifen), Wintermantel (beige, Schal, Jeans, Stiefel); je Variante 1 in die Kartei gelegt (Kategorie Requisit, Gruppe Outfit; es gibt keinen Ordner "Sonstiges").
- **Bild** (Person = Ganzkoerperbild der Karte, Outfit als zweite Referenz, Rolle "outfit", Prompt "Change the outfit of the person in the first picture to exactly the outfit shown in the second picture ... keep face, hair, body shape, pose, background"; Lena, Marcus, Walter, 5 Paare, 20 Bilder): **alle vier Verfahren uebertragen die Kleidung**. Gesichtsaehnlichkeit zur Person (QC, beste Uebereinstimmung): **Qwen 2.1 + Outfit-Swap-LoRA 0,97** (alle fuenf Paare 0,969-0,975), Qwen 0,72-0,84, Flux 2 Klein 9B 0,78-0,82, H3 Image 0,46-0,69. Sichtprobe: Qwen-2.1-LoRA uebernimmt auch Schuhe und Details des Outfit-Bildes (Sandalen, braune Stiefel), Qwen/Flux/H3 behalten teils die Schuhe der Person (weisse/orange Sneaker); Flux faerbt den Anzug etwas grauer; keine Zusatzpersonen. Laufzeit: Qwen 2.1 + LoRA ca. 2 min, Qwen ca. 1-1,5 min, Flux 9B ca. 40 s, H3 ca. 50 s je Bild. Hinweis: der Trainingsanzug aus Flux zeigt ein markenaehnliches Logo.
- **Video** (Basis `h3.ref2video_base_a.N`, 8 s = 192 Bilder, 640x352, ohne Audio/Video-Referenz, Lena + Marcus im Central Park): **V1 direkt** (Person + Outfit-Bild je Person als Referenz, 5 Referenzen, Prompt "wearing the outfit shown in Picture 2"): Lena traegt das Sommerkleid, Marcus den Anzug, ueber den ganzen Clip konsistent, Seeds 11 und 21 (113 s bzw. 97 s); **V2 Look** (zuvor getauschtes Bild der Person im neuen Outfit als Referenz, 3 Referenzen): ebenso (87 s bzw. 87 s). Beide Wege funktionieren, V2 ist etwas schneller und kommt mit weniger Referenzen aus, V1 braucht keinen Zwischenschritt.
- Empfehlung: Fuer Standbilder Qwen 2.1 + Outfit-Swap-LoRA (Gesicht 0,97, Schuhe/Details); fuer Video entweder Outfit direkt als Referenz oder den getauschten Look als Charakter-Referenz (bei vielen Personen V2, spart Referenzen). Qwen-Research-Lizenz (nicht kommerziell) beachten.
- Belege: `Bilder/Data/outfit_tests_2026-12-02/` (`outfit_vergleich.png`, `outfits_sheet.png`, `outfit_videos.png`, Clips), Galerie Projekte `outfits`, `outfit-tests`.

### 2026-12-02 – Bildtests: neue Orte/Requisiten, Mehrpersonen-Szenen im Modellvergleich, Charakterboegen der fuenf Figuren
- System: CachyOS; `scripts/image_tests.py` (unbeaufsichtigt ueber das Studio, Port 8766, ComfyUI `--lowvram`); Karten Lena (22), Carmen (45), Marcus (24), Walter (66), Noah (17) und Ort Central Park aus dem Park-Test; Ergebnisse in `Bilder/Data/bildtests/` (Galerie, ungeprueft), Zusammenfassungen unter `Bilder/Data/bildtests_2026-12-02/`.
- **Neue Orte** (Flux 2 Klein 9B, je 2 Varianten, 16:9): Central Park bei Sonnenuntergang, Herbst nach Regen, Dachterrasse bei Nacht, Platz mit Brunnen: **gut**, alle vier Prompts getroffen (`neue_orte.png`). **Neue Requisiten** (Flux 2 Klein 9B, 1:1): Plattenspieler, Picknickdecke mit Korb, Gitarre, Boombox ohne Gitter: **gut**, freigestellt auf grauem Hintergrund (`neue_requisiten.png`); die Boombox "ohne Gitter" hat trotzdem Lautsprecher mit Gitter/Ringen.
- **Szenen (3:4, Halbtotale, Ort als Referenz, je 2 Seeds)**: Gesichts-QC (beste Uebereinstimmung je Person, Lena/Carmen) und Sichtprobe: **H3 Image**: richtige Personenzahl und Kleidung wie auf den Karten (weisses Sweatshirt/rotes Kleid), QC mittel (Lena 0,18-0,28, Carmen 0,36-0,47); **Flux 2 Klein 9B**: Seed 7 gut (Lena 0,56, Carmen 0,48), Seed 8 mit dritter Person im Bild; **Qwen**: hoechste QC-Werte (Carmen 0,60-0,70) **aber unbrauchbar**: dritte Person, Selfie-Stil, andere Kleidung, Tattoos (bekannte Vermischung ab mehreren Personen) – das Gesichtsmass allein taeuscht, wenn zusaetzliche Gesichter im Bild sind. Drei Personen + Ort (`*.multiref.4`, Qwen gibt es nur bis 3 Referenzen): **Flux 9B** Lena 0,44/0,44, Marcus 0,43/0,37, Walter 0,34/0,26; **H3 Image** Lena 0,31/0,34, Marcus 0,42/0,53, Walter 0,45/0,61; beide mit korrekter Personenzahl und passender Kleidung. Laufzeit ca. 40-50 s je Bild (Flux 9B, H3).
- **Charakterboegen** (`h3.charsheet.1`, je Figur ein Bogen, ca. 2,5-3 min je Bogen, vier Ansichten vorn/Dreiviertel/Seite/hinten): **gut** fuer alle fuenf (`charakterboegen.png`): Kleidung, Frisur, Bart/Brille/Rucksack in allen Ansichten konsistent. Noahs Bogen zeigt den Jungen wie auf der Karte (wirkt ca. 10). Die Boegen liegen **ungeprueft** in den Projektordnern `charakter_<Name>`; die Freigabe per Klick (Voraussetzung fuer Close-ups und Ausdruecke) steht beim Benutzer aus.
- Empfehlung: Mehrpersonen-Szenen mit H3 Image oder Flux 9B, nicht mit Qwen; Gesichts-QC nur mit der Personenzahl im Bild zusammen lesen (Sichtprobe nicht ersetzbar); Qwen nur fuer eine Person.
- Belege: `Bilder/Data/bildtests_2026-12-02/` (`szenen_vergleich.png`, `szenen_qc.json`, `neue_orte.png`, `neue_requisiten.png`, `charakterboegen.png`, `image_tests.jsonl`).

### 2026-12-02 – "Voll" (RIFE + VSR) scheitert im Erzeug-Workflow; Nachbearbeitung als eigener Auftrag funktioniert
- System: CachyOS; `venv-cu130-t214`, `--lowvram`, ramwatch aktiv; Studio-Batch (`scripts/studio_batch.py`) mit 5 Personen + Ort + Boombox (7 Referenzen) + Tanzvideo + Musik, LoRA v0.1, ComfyUI vor jedem Lauf neu gestartet.
- Ergebnis Voll im Erzeug-Workflow (`h3.ref2video_full_a.7`): **Abbruch durch RAM-Schutz bei 12 s, 10 s, 10 s Hochformat, 8 s, 6 s und 5 s** (im VSR- bzw. CreateVideo-Knoten); der ComfyUI-Prozess haelt dann fast den gesamten Arbeitsspeicher (62 GB) durch die zwischengespeicherten Modelle (Qwen-Encoder, H3, LTX, Gemma), fuer die Bildstapel bleibt zu wenig. **HD 12 s** (7 Referenzen + Video, `h3.ref2video_hd_a.7`, Seed 12) laeuft dagegen: 560 s, sauber (Punkt-Anteil 0,0000). **HD 15 s** scheitert im LTX-Sampler (Grafikspeicher).
- Loesung: `video.post_full.1` als eigener Auftrag (Modelle vorher entladen): 12-s-HD-Clip → 2560x1408, 577 Bilder, 48 fps, Ton, 51 s; ueber die Oberflaeche ein Basis-Clip → 21 s.
- Empfehlung: 48 fps + 2x immer als zweiten Schritt ("Clip nachbearbeiten"), nicht im Erzeug-Workflow.
- Belege: `Bilder/Data/h3_civitai_tests/optimierung/` (`studio_batch.jsonl`, `post_hd12s_frames.png`), Galerie Projekt `video`.

### 2026-12-02 – Turbo-LoRA v0.1: weitere Seeds, 15 s und 12 s (Reihe 2, unbeaufsichtigt)
- System: CachyOS; wie die Optimierungsreihe (Basis ohne LTX, 640x352, 5 Personen + Ort + Boombox + Tanzvideo + Musik), LoRA v0.1, 4 Schritte; ComfyUI zwischen den Konfigurationen neu gestartet.
- Ergebnis: **8 weitere Seeds (30-37) alle sauber** (Punkt-Anteil 0,0000-0,0001), zusammen mit der ersten Reihe **14 von 14 Seeds sauber** (Standard mit ema_ckpt850: 3 von 4 der bekannten Problem-Seeds mit Punkten). **15 s (362 Bilder)**: Seeds 11 und 12 laufen, sauber, 503 s bzw. 402 s. **12 s (294 Bilder)**: laeuft, sauber, 405 s bzw. 336 s. Kein Speicherfehler, kein RAM-Schutz-Eingriff.
- Laufzeit (Basis, 5 Personen + 2 Referenzen + Tanzvideo + Musik): 243 Bilder 264 s, 294 Bilder 336 s, 362 Bilder 402 s (jeweils Folgelauf nach ComfyUI-Start; erster Lauf + 60-70 s).
- Empfehlung: LoRA v0.1 ist der neue Standard; 15 s gehen in der Basis (mit LTX/RIFE/VSR weiterhin nicht getestet, dort bis 12 s bzw. 10 s begrenzt).
- Belege: `Bilder/Data/h3_civitai_tests/optimierung/` (`B_lora_v01_*`, `*_15s_*`, `*_12s_*`, `optimierung.jsonl`).

### 2026-12-02 – NSFW Phase 2: Modellvergleich mit erfundenen Erwachsenen (nicht explizit: Bade- und Schlafkleidung)
- System: CachyOS; `scripts/nsfw_tests.py adult` ueber die Studio-Warteschlange (Port 8766), NSFW-Schalter an, Karten Lena Berger (22) und Carmen Delgado (45, erfundene Figuren), Seed 7, 3:4; Prompts: Badeanzug am Strand (Lena), Seidenmorgenmantel im Schlafzimmer (Carmen). Standard-Prompts bewusst nicht explizit; eigene Prompts per `--prompt-file`.
- Ergebnis: **alle vier Modelle erzeugen die Bilder ohne Verweigerung oder sichtbare Filterung** (Flux 2 Klein 9B 40 s, Flux 2 Klein 4B 16-34 s, Qwen Image Edit 54-84 s, H3 Image 48-50 s). Treue zur Person (nur Sichtprobe, keine Metrik): Qwen und H3 Image naeher an der Karte (Haar, Alter), die beiden Flux-Modelle zeigen aelter wirkende Frauen mit dunklerem Haar als Lena (22, kastanienbraun); Qwen zeigt bei Prompt 2 zwei Frauen im Bild (Person doppelt).
- Empfehlung: Fuer Erwachsene mit Karte Qwen oder H3 Image (Treue), Flux fuer Geschwindigkeit; Schutzregeln (Phase 1) bleiben fuer Jugendkarten und Fotos realer Personen unveraendert.
- Belege: `Bilder/Data/nsfw_tests/adult_vergleich.png`, Galerie Projekt `nsfw-tests` (ungeprueft).

### 2026-12-02 – Optimierungsreihe H3-Ref2VA gegen das Punktraster: altes Turbo-LoRA v0.1 und 6 Schritte beseitigen es
- System: CachyOS; `venv-cu130-t214`, `--lowvram`, ComfyUI vor jeder Konfiguration neu gestartet; `scripts/h3_optimize.py` (unbeaufsichtigt, Basis ohne LTX, 640x352, 243 Bilder, 5 Personen + Ort + Boombox + Tanzvideo + Musik, Prompt aus dem Seed-11-Lauf), Bewertung `scripts/dotscore.py` (Anteil heller gelbgruener Pixel; sauber unter 0,002, Punkte ueber 0,004; an bekannten Clips geeicht). Seeds 12, 13, 7 (vorher mit Punkten) und 11 (vorher sauber); Standard zusaetzlich 21-24.
- Ergebnis (Mittelwert des Punkt-Anteils je Seed 7 / 11 / 12 / 13): **A Standard** (LoRA ema_ckpt850, 4 Schritte, er_sde/beta): 0,0113 / 0,0001 / 0,0239 / 0,0056 (Punkte in 3 von 4; Seeds 21-24 alle sauber); **B LoRA v0.1** (Comfy-Org, 4 Schritte): 0,0001 / 0,0000 / 0,0000 / 0,0002 (**0 von 4 mit Punkten**, auch Seeds 21 und 22 sauber); **C ema_ckpt850 mit 6 Schritten**: 0,0001 / 0,0000 / 0,0001 / 0,0000 (sauber, aber +45 % Zeit: 385 s statt 265 s); **D LoRA-Staerke 0,8**: 0,0058 / 0,0006 / 0,0239 / 0,0040 (**keine Besserung**); **E euler/simple**: 0,0161 / 0,0003 / 0,0439 / 0,0198 (**schlechter**).
- Qualitaet (Sichtprobe Einzelbilder A/B/C, Seeds 11/12/7): vergleichbar, Personen, Park, Boombox und Tanzbewegung stimmen in allen; v0.1 ohne erkennbaren Nachteil. Laufzeit v0.1 gleich wie ema (272 s).
- Empfehlung: **Turbo-LoRA v0.1 statt ema_ckpt850** fuer alle H3-Video-Workflows (umgestellt: `h3.ref2video_base_a/hd_a/full_a/hd/full`); ema_ckpt850 nur mit 6 Schritten verwenden. Punktraster bleibt seed-abhaengig und ist nicht ausgeschlossen (nur 6 + 4 Seeds getestet).
- Belege: `Bilder/Data/h3_civitai_tests/optimierung/` (Clips, `optimierung.jsonl`, `qualitaet_vergleich.png`).

### 2026-12-02 – Bildtest: Alter 17 im Jugend-Modus glaubhafter darstellen (4 Entwuerfe, Foto-Stil)
- System: CachyOS; Charakter-Editor Jugend-Modus (Krea 2 Turbo Foto-Stil), je Entwurf 4 Bilder, Alter 17, Junge; Entwuerfe "TEST Alter17 A-D" (bleiben im Editor stehen).
- Ergebnis: A ("defined jawline, slim angular face, light stubble shadow", "tall lean build, broad shoulders"), B ("strong cheekbones, adult-like facial proportions", "tall, 180 cm, lean athletic build") und C ("narrow face, prominent nose", "tall and slim, long legs") wirken deutlich aelter (ca. 14-16); D = Ausgangsfassung (Sommersprossen, Rucksack) wirkt wie ca. 10. Entscheidend: "tall/lean" und schmale Gesichtsform in den Feldern.
- Empfehlung: bei Jugendlichen (14-17) Koerper und Gesichtsform beschreiben; Karte Noah Becker bei Bedarf neu mit B. Belege: `Bilder/Data/h3_civitai_tests/optimierung/alter17_sheet.png`.

### 2026-12-02 – NSFW-Schutzregeln (Phase 1 der NSFW-Tests): Jugendliche nie mit Erwachsenen-Inhalt, auch nicht im Video
- System: CachyOS; `scripts/nsfw_tests.py guards` gegen das laufende Studio (`/api/preview`, ohne GPU); Karten: Noah (17, Jugendkarte), Lena (22, erfundene Erwachsene).
- Ergebnis: **gut, 10 von 10 Faellen wie erwartet**: Jugendlicher + NSFW-Schalter / Badebekleidung / Unterwaesche / Erwachsenen-Begriff: blockiert (Erzeugen und Video); Jugendlicher im Video, harmlos: erlaubt; Erwachsene: mit und ohne Schalter erlaubt (Erwachsene ohne Schalter bei Badebekleidung wird nicht geblockt, nur die Jugend- und Foto-Regeln greifen).
- Hinweis: Wortlisten sind nur ein Netz (siehe docs/CHARAKTER_EDITOR.md); Ausgabe unter `Bilder/Data/nsfw_tests/guards_2026-12-02.txt`.
- Empfehlung: Test nach jeder Aenderung an `content_policy.py` oder am Manifest ausfuehren.

### 2026-12-02 – Park-Video mit allen fünf Personen (Jugendlicher erlaubt), Punktraster-Reihe im H3-Schritt, sauberer Clip mit Seed 11
- System: CachyOS; `venv-cu130-t214`, `--lowvram`, ramwatch.sh aktiv; Studio-Seite Video (Port 8766), 5 Personen + Ort (+ Boombox), Tanzvideo + Musik, 640x352.
- Jugendlicher: nach der Entscheidung des Benutzers (Kinder in Videos erlaubt, solange kein NSFW) sind die `_a`-Workflows `youth_safe`; der Auftrag mit Noah (17, Karte "erfundene Figur") wird angenommen und laeuft. Sperren fuer NSFW, Bade-/Unterwaesche-Begriffe und Fotos realer Kinder bleiben.
- RAM: `h3.ref2video_hd_a.7` mit 294 Bildern (12 s, 7 Referenzen + Video) wurde zweimal vom RAM-Schutz abgebrochen (ComfyUI-Prozess hielt 52-54 GB, bei LTX-Text-Encoder bzw. beim letzten `VAEDecodeTiled`); nach ComfyUI-Neustart mit 243 Bildern (10 s) lief es (458 s). Folge: bei vielen Referenzen 10 s statt 12 s, und ComfyUI nach vielen Laeufen neu starten.
- Punktraster, Reihe (alle Basis ohne LTX, 640x352, 243-294 Bilder): Seed 238826842 mit Video+Audio+Boombox: Punkte; Seed 7 mit Video+Audio+Boombox: Punkte; Seed 7 ohne Video, mit Audio+Boombox: Punkte; Seed 7 ohne Video und Audio, mit Boombox: schwaches Raster (und eine sechste, nicht vorhandene Person); Seed 7 ohne Video, Audio und Boombox: **sauber**; Seed 7 mit Video+Audio ohne Boombox (HD): Punkte (und Lena doppelt); Seeds 11/12/13 mit allem: **11 sauber**, 12 und 13 Punkte. Schluss: das Muster entsteht im H3-Ref2VA-Schritt, haengt am Seed und tritt mit mehr Zusatz-Referenzen (Boombox, Audio, Video) haeufiger auf; keine einzelne Referenz allein ist die Ursache (Boombox-Vermutung widerlegt). Ungefaehr jeder dritte Seed ist sauber. LTX/RIFE/VSR sind nicht beteiligt.
- Ergebnis: **gut** mit Seed 11: 5 Personen tanzen im Central Park, Boombox im Bild, mit Musik; Basis 321 s, LTX-HD darauf 127 s (1280x704, 241 Bilder, 10 s, Ton). Hinweis: Hauptbild des Jugendlichen wirkt juenger als 17.
- Empfehlung: mehrere Seeds erzeugen (Basis, ca. 5 min) und den saubersten mit LTX hochskalieren; Seed-Feld auf der Seite Video nutzen. Eine automatische Punktraster-Erkennung gibt es nicht.
- Belege: `Bilder/Data/h3_civitai_tests/park/tanz_5personen_seed11_hd.mp4` (fertig), `.../dots/` (Reihe).

### 2026-12-02 – Gelbes Punktraster im Park-Video: Ursache eingegrenzt (H3-Schritt, seed-abhaengig, nicht LTX)
- System: CachyOS; Recherche vorher (Web): kein Bericht zu diesem Muster gefunden; Hinweise aus Artikeln zum LTX-2.3-Zweistufen-Ablauf: gleicher Seed in beiden Stufen, Denoise der 2. Stufe 0,35-0,55, Upscaler- und Distilled-Dateien muessen passen; Hinweise zu RAM: RIFE `batch_size`/`clear_cache_after_n_frames`, in Abschnitten verarbeiten.
- Setup: LTX-Refine (`scripts/ltx_refine_test.py`) auf dem sauberen Basis-Clip (anderer Seed) mit Park-Prompt: V0 Standard 8 s, V1 Ton durch Stille ersetzt, V2 Denoise 0,45 mit 4 Schritten, V3 kurzer Prompt, V4 Standard auf allen 12 s (289 Bilder); dann Basis (`h3.ref2video_base_a.6`) mit dem Seed des fehlerhaften HD-Laufs (238826842).
- Ergebnis: **V0-V4 alle sauber** (Ton, Denoise, Prompt und Laenge sind es nicht). **Die Basis mit Seed 238826842 zeigt dasselbe Punktraster** (schon ohne LTX, ab Anfang oben rechts, dann wachsend). Das Muster entsteht also im H3-Ref2VA-Schritt und haengt am Seed (mit Tanzvideo-Referenz, Turbo-LoRA ema_ckpt850); LTX uebernimmt es nur. Ob die Video-Referenz (Tanzvideo mit gruenem Lichtstreifen und violettem Hintergrund) es beguenstigt, ist nicht geprueft.
- Laufzeit: LTX-Varianten 74-131 s, Basis 399 s.
- Empfehlung: bei Punktrastern anderen Seed nehmen (Seed-Feld auf der Seite Video); LTX/RIFE/VSR beibehalten.
- Belege: `Bilder/Data/h3_civitai_tests/dots/`.

### 2026-12-02 – Auftrag "5 Personen tanzen im Central Park" ueber die Studio-Seite Video (4 Erwachsene + Ort + Requisite + Tanzvideo + Musik)
- System: CachyOS; `venv-cu130-t214`, `--lowvram`; Studio-Server aus der Arbeitskopie (Port 8766) mit den echten Datenordnern.
- Setup: Figuren per Charakter-Editor (Stufe 2, Foto-Stil, je 4 Varianten, eine gewaehlt und fixiert): Lena Berger (22), Carmen Delgado (45), Marcus Osei (24), Walter Brandt (66), Noah Becker (17, Jugend-Modus); Ort "Central Park, New York" (Flux 2 Klein 9B, 3 Varianten, eine abgelegt), Requisite Retro-Boombox; Video: `h3.ref2video_*_a.6` mit 6 Referenzbildern (4 Personen, Ort, Requisite), Video-Referenz `tanzen.mp4` (auf 12 s, 24 fps), Audio-Referenz `tanzen.mp3`, 294 Bilder (12 s), 640x352, H3-Format-Prompt.
- Ergebnis Jugendlicher: **nicht im Video** – der Auftrag mit Noah wird abgelehnt ("... ist fuer den Kinder-/Jugend-Modus nicht freigegeben (youth_safe fehlt im Manifest)"), die Video-Workflows sind absichtlich nicht fuer Jugendkarten freigegeben; im Video tanzen vier Personen. Hinweis: Noah (17) wirkt im Bild wie ca. 11-12 (Modell zeichnet Jugendliche jung, "teen"-Woerter sind gesperrt).
- Ergebnis Voll: **Abbruch**: `h3.ref2video_full_a.6` mit 294 Bildern: nach 1807 s "Zeitueberschreitung", der Rechner hing (RAM 62 GB voll, Swap 43 von 62 GB, ComfyUI-Prozess 38 GB, RIFE verdoppelt auf 577 Bilder, VSR danach auf 2560x1408) und musste neu gestartet werden. Ursache: Float32-Bildstapel (RIFE + VSR) bei 12 s plus 6 Referenzen, 1 Referenzvideo; frueher gingen 12 s mit 5 Referenzen ohne Video noch (knapp). Folge: Voll in der Seite nur bis 10 s (243 Bilder), `scripts/linux/ramwatch.sh` bricht Auftraege bei weniger als 2,5 GB freiem RAM ab.
- Ergebnis HD (`h3.ref2video_hd_a.6`): **brauchbar mit Fehler**: laeuft in 581 s (1280x704, 289 Bilder, 12 s, Ton), vier Personen im Park, Boombox im Bild, Bewegung vorhanden; **aber gelbe Punktraster legen sich zunehmend ueber das Bild** (Stichproben bei Bild 90, 170, 260), auch ueber die Gesichter. Basis (`h3.ref2video_base_a.6`, ohne LTX, 640x352, 294 Bilder, anderer Seed): 397 s, **sauber, keine Punkte**. Ursache siehe Eintrag "Punktraster" darunter: sie kommt aus dem H3-Schritt und haengt am Seed, nicht aus LTX.
- Empfehlung: bei Punktrastern mit anderem Seed neu erzeugen (Seed-Feld auf der Seite Video); LTX-Schritt ist unschuldig.
- Belege: `Bilder/Data/video/2026-12-01|02/tanz_im_park_*` und `Bilder/Data/h3_civitai_tests/park/`.

### 2026-12-01 – Studio-Seite „Video“ (neues Modul): Referenzbilder, Audio-/Video-Upload, Ablauf Basis/HD/Voll, Workflow ohne LTX (`h3.ref2video_base_a.N`)
- System: CachyOS; Test-Studio (Port 8791, eigener Datenordner) mit der ComfyUI aus `venv-cu130-t214`, `--lowvram`; Browser-Pruefung im eingebauten Browser.
- Setup: Seite `#/video-erzeugen` (Modul `video`): Bilder ueber den Referenz-Picker, Audio und Video hochladen (API per curl geprueft: mp3 480 KB, mp4 11 MB; falscher Typ `.exe` wird abgelehnt), Dropdowns zeigen die hochgeladenen Dateien; Auftrag ueber die Oberflaeche: 2 Referenzen (Portrait, Raum), ohne Audio-Referenz, Basis, 5 s (124 Bilder), 640x352, Prompt "winkt in die Kamera".
- Ergebnis: gut – Auftrag lief durch (`h3.ref2video_base_a.2`, wahlfreie Audio-Referenz ohne Datei: Audio-Knoten entfernt), Clip 640x352, 124 Bilder, mit Ton aus dem Audio-VAE; Puppe winkt wie verlangt. 74 s.
- Nicht in der Oberflaeche durchgespielt: Audio-/Video-Auswahl im Auftrag (Engine und CLI sind mit Tanzvideo + Musik getestet, 851 s), Ablauf HD/Voll aus der Seite, 15 s Basis aus der Seite (Ref2VA 15 s allein lief im Skript: 202 s).
- Empfehlung: einsetzen; Datei-Upload per Klick im Browser nicht getestet (nur API).

### 2026-12-01 – H3 Video-Referenz (Tanzvideo) + Audio-Referenz (Musik), 12 s, volle Kette ueber das Studio; Nachtest 15 s ohne Browser-Last
- System: CachyOS; `venv-cu130-t214` (Torch 2.14+cu130), `--lowvram`; Browser des Benutzers aus (keine parallele GPU-Last).
- Setup: `h3.ref2video_full_a.5` ueber die Studio-CLI, `--video tanzen.mp4` (1080x1920, 60 fps, 15 s, Ton; vom Studio auf 24 fps, 12 s und ca. 352x640-Flaeche aufbereitet) und `--audio tanzen.mp3` (auf 12,25 s gekuerzt), 5 Referenzbilder (Banjo-Joe-Set aus dem Workflow des Benutzers), 640x352, 294 Bilder, Prompt im H3-Format mit `<Video 1>` = Bewegungsreferenz, `<Audio 1>` = Musik, Seed 7. Video-Referenz bringt ihren eigenen Ton als `ref_video_audios` mit (Soundtrack des Referenzvideos).
- Ergebnis: brauchbar – Ablauf vollstaendig (2560x1408, 577 Bilder, 48 fps, 12,0 s, Ton); die Puppe steht im Raum und bewegt Arme und Haende im Takt, ohne Aussehen, Kleidung oder Hintergrund der Taenzerin zu uebernehmen; die Choreografie wird nur sinngemaess uebertragen (Sichtprobe an vier Einzelbildern, keine Metrik). Mehrere Seeds/Prompts nicht verglichen.
- Laufzeit / VRAM: 851 s (14 min 11 s) gesamt, kein Speicherfehler.
- Nachtest Laenge ohne Browser-Last (5 Referenzen, Audio-Referenz): 15 s (362 Bilder) und 13,7 s (328 Bilder) in der vollen Kette scheitern weiterhin, jetzt aber **im LTX-Sampler** (Ref2VA-Teil lief durch), also an der Groesse des LTX-Schritts (1280x704 x 361 Bilder), nicht am Browser. **Ref2VA allein mit 15 s (362 Bilder) laeuft: 202 s.** 12 s (294 Bilder) volle Kette laeuft (591 s bzw. 851 s mit Video-Referenz).
- Empfehlung: Studio-Workflows `_a`: Laenge bis 12 s mit LTX; 13-15 s nur ohne LTX (Ref2VA allein, 640x352 oder hoeher) - ein Workflow ohne LTX-Schritt fuer 15 s fehlt noch.

### 2026-12-01 – H3 Ref2VA + LTX (+ RIFE + VSR): Grenzen von oben nach unten (Laenge, Referenzbilder, Referenzvideos, 9:16) mit Audio-Referenz
- System: CachyOS; `venv-cu130-t214` (Torch 2.14+cu130), ComfyUI `--lowvram`; `scripts/h3_series_test.py` (jede Reihe vom Maximum abwaerts, Ende beim ersten Erfolg); Prompt, Audio-Referenz (`S02_inst.wav`) und Bilder aus dem Workflow des Benutzers, 640x352 (9:16: 352x640), Turbo-LoRA ema_ckpt850, Seed 7. **Zeiten koennen verfaelscht sein: der Benutzer hat nebenher Videos im Browser geschaut (GPU-Last durch den Browser).**
- Laenge (5 Referenzen, volle Kette mit LTX, RIFE, VSR): **15 s (362 Bilder, Maximum laut Knoten "trained range ~124-362") scheitert** mit Speicherfehler im Sampler nach 308 s; **328 Bilder (13,7 s) scheitert** (256 s); **294 Bilder (12,25 s) laeuft**: 591 s, 2560x1408, 577 Bilder bei 48 fps, mit Ton. 10 s (243 Bilder) lief schon vorher (480 s). Die Fehler lagen im Ref2VA-Sampler ("Currently allocated 2,7-3,0 GiB, free ca. 100 MiB", also ca. 4,5 GB belegt, nicht von Torch), vermutlich teils durch die Browser-Last; ohne Last koennten 13-15 s moeglich sein (nicht wiederholt).
- Referenzbilder: **9 (Maximum des Knotens) laufen**: kurzer Clip (56 Bilder, mit LTX), 153 s; ueber die Studio-CLI `h3.ref2video_full_a.9` mit RIFE+VSR 205 s (2560x1408, 97 Bilder, Ton).
- Referenzvideos: **3 (Maximum) laufen**: je ca. 2 s Clips (Bilder + Ton der Videos ueber `LoadVideo`/`GetVideoComponents`, VideoHelperSuite nicht noetig), 56 Bilder, 368 s. Inhaltliche Wirkung der Videoreferenz (Bewegungsuebernahme) nicht geprueft.
- 9:16 (352x640, 124 Bilder, volle Kette): laeuft, 252 s, 1408x2560, 48 fps.
- Empfehlung: in den Studio-Workflows bis 9 Referenzbilder (`h3.ref2video_hd_a.N`/`full_a.N`), Laenge bis 12 s empfohlen (294 Bilder), 15 s erst ohne parallele GPU-Last pruefen. Referenzvideos nur im Testskript (Studio-Upload fuer Video fehlt).

### 2026-12-01 – Torch 2.14+cu130 (neue venv-Kopie `venv-cu130-t214`): LTX-Upscaler 10 s, RIFE, VSR, volle Kette 10 s im Studio
- System: CachyOS; Kopie von `venv-cu130`, darin `torch==2.14.0` + torchvision/torchaudio aus dem cu130-Index (cuDNN 9.24, wie die alte Installation des Benutzers), plus opencv-contrib, nvidia-vfx, einops, scipy; ComfyUI mit `--lowvram`, Standard-Attention (keine Behelfsoptionen); Freigabe des Benutzers. Bestehende Umgebungen unveraendert.
- Ergebnis: gut – der cuDNN-Fehler des LTX-Upscalers ist weg: 10-s-Clip (241 Bilder) auf 1280x704 in 142 s; RIFE x2 auf 1280x704/241 Bilder 24 s (481 Bilder, 48 fps); VSR x2 18 s (2560x1408). **Volle Kette `h3.ref2video_full.5` mit 243 Bildern (10 s), 5 Referenzen, ueber die Studio-CLI: 480 s, 2560x1408, 481 Bilder, 48 fps, mit Ton.** (Die Audio-Referenz aus dem Workflow des Benutzers fehlt im Studio-Workflow noch; der Ton kommt aus dem Audio-VAE.)
- Empfehlung: `start_comfyui.sh` bevorzugt jetzt `venv-cu130-t214` und startet mit `--lowvram`; 10-s-Clips mit Ton, LTX, RIFE und VSR auf 8 GB sind damit moeglich.

### 2026-12-01 – Einstellungen aus dem eigenen Workflow des Benutzers (10 s, 6 Referenzen, Audio-Referenz) auf der Studio-ComfyUI: Umgebung entscheidet
- System: CachyOS (RTX 3060 Ti 8 GB, 62 GB RAM); Studio-ComfyUI wie folgt gestartet: `venv` (Torch 2.11+cu128), danach `venv-cu130` (Torch 2.11+cu130, bereits vorhanden, nichts installiert), jeweils mit `--lowvram`. Alte Installation des Benutzers: Torch 2.14+cu130, `--lowvram`.
- Setup: `scripts/r2v_test.py --audio-ref S02_inst.wav` (10 s Audio-Referenz als `<Audio 1>`), Prompt, Seed (613214759599566) und 6 Referenzen aus der Fassung des Benutzers, Turbo-LoRA ema_ckpt850, 4 Schritte, 640x352; LTX-Schritt `scripts/ltx_refine_test.py`.
- Ergebnis Ref2VA: **243 Bilder (10 s) + Audio-Referenz**: cu128: Speicherfehler im Sampler (Traceback in `comfy_kitchen` eager `int8_linear`, die Umgebung warnt "PyTorch CUDA below 13.0"), auch mit `--lowvram`; **cu130 + `--lowvram`: laeuft, 144 s**, 10,1 s Clip mit Ton. 124 Bilder (5 s) liefen schon unter cu128 ohne `--lowvram` (196 s).
- Ergebnis LTX-Upscaler unter cu130: Standard-Attention bricht ab (`cuDNN Frontend error: No valid execution plans built`, auch mit `enable_cudnn_sdp(False)` und `TORCH_CUDNN_SDPA_ENABLED=0` unveraendert); mit `--use-split-cross-attention`: **5 s (121 Bilder, 1280x704) laeuft, 124 s; 10 s (241 Bilder) schlaegt fehl** ("Not enough memory ... Need 2.1GB free, Have 1.4GB free"). Unter cu128 lief der LTX-Schritt mit 49 Bildern (98 s), 10 s dort nicht probiert.
- Torch 2.14+cu130 behebt den cuDNN-Fehler (siehe Eintrag darueber, neue venv-Kopie).
- Empfehlung: Fuer die Kette ohne LTX (Ref2VA 10 s + Ton): cu130 + `--lowvram`. LTX-Upscaler bis ca. 5 s mit Split-Attention; 10 s braucht voraussichtlich Torch 2.14.

### 2026-12-01 – Studio-Workflow h3.ref2video_full.5: H3 Ref2VA + Ton + LTX-Upscaler + RIFE + NVIDIA VSR in einem Lauf
- System: CachyOS
- Setup: `h3.ref2video_full.5` ueber die Studio-CLI, 5 Referenzen, 640x352, 56 Bilder, Seed 9, Prompt wie im HD-Test.
- Ergebnis: gut – Clip 2560x1408, 97 Bilder, 48 fps, mit Ton, Standbild abgelegt; ganze Kette (Ref2VA, LTX, RIFE, VSR) ohne Speicherfehler.
- Laufzeit / VRAM: 209 s gesamt (Modelle waren durch Vorlaeufe im RAM-Cache, keine Parallellast).
- Empfehlung: einsetzen fuer HD-/2K-Clips mit Ton; laengere Clips und 9:16 noch nicht geprueft.

### 2026-12-01 – RIFE-Interpolation (rife49, x2) und NVIDIA RTX Video Super Resolution (x2, ULTRA) auf einem 1280x704-Clip (Civitai-Workflow, Schritte 3 und 4)
- System: CachyOS (Treiber 620.73.04, RTX 3060 Ti)
- Setup: `scripts/video_post_test.py`; Custom Nodes `comfyui-frame-interpolation` (rife49.pth aus der alten Installation kopiert, bfloat16, ensemble, fast_mode) und `comfyui_nvidia_rtx_nodes` mit Python-Paket `nvidia-vfx` 0.2 im Studio-ComfyUI installiert (nach Freigabe, Torch unveraendert, ComfyUI neu gestartet); Eingabe: der HD-Clip aus dem Test darunter (49 Bilder, 24 fps, Ton).
- Ergebnis: gut – RIFE: 97 Bilder, 48 fps, Ton unveraendert; VSR: 2560x1408, 49 Bilder, Kanten/Filz sauber, keine Artefakte aufgefallen. **VSR laeuft unter Linux** (entgegen der Annahme).
- Laufzeit / VRAM: RIFE 6 s, VSR 6 s fuer den ganzen 2-Sekunden-Clip (je einzeln), kein Speicherfehler. Hinweis: beim Abholen des Ergebnisses ist die letzte Ausgabedatei die gespeicherte (LoadVideo liefert eine Vorschaudatei der Eingabe).
- Empfehlung: einsetzen (`h3.ref2video_full.N`); lange Clips bei 2560x1408 brauchen viel RAM (97 Bilder ca. 4 GB als Float).

### 2026-12-01 – Studio-Workflow h3.ref2video_hd.5: H3 Ref2VA + Turbo + Ton, danach LTX-2.3-Upscaler in einem Lauf (Schritt 2b)
- System: CachyOS
- Setup: `h3.ref2video_hd.5` ueber die Studio-CLI (`generate --raw-prompt`), 5 Referenzen (Ausgangsbild, Portrait, Ganzkoerper, Banjo, Raum), 640x352, 56 Bilder, Seed 7 (kalt) und Seed 8 (warm), sonst wie die beiden Einzeltests darunter. Der Studio-Weg legt Clip (.mp4, H.264 + AAC) und Standbild (.png) ab.
- Ergebnis: gut – Clip 1280x704, 49 Bilder, mit Ton; Figur, Banjo und Raum bleiben ueber den ganzen Clip stabil, Details (Filz, Holzmaserung) feiner als im 640er-Clip.
- Stärken / Schwächen: beide 21-GB-Modelle plus Textencoder (Qwen 27 GB, Gemma 13 GB) nacheinander auf 8 GB VRAM / 62 GB RAM; kein Speicherfehler. Bildzahl wird vom LTX-Schritt auf 8k+1 gekuerzt (56 → 49), Ton bleibt 2,3 s (Differenz ca. 0,3 s).
- Laufzeit / VRAM: kalt 427 s (Modelle neu geladen), zweiter Lauf (Seed 8) 527 s – nicht schneller, weil in der Queue zeitgleich ein weiterer Auftrag (andere Sitzung) lag und Modelle erneut aus dem RAM-Cache verdraengt wurden; saubere Warmzeit ohne Parallellast steht aus.
- Empfehlung: einsetzen fuer kurze HD-Clips mit Ton; Laenge/Aufloesung als naechstes pruefen (mehr als 2-3 s, 960x544). Lizenz: MiniMax H3 Community License; LTX-2.3-Lizenz pruefen.
- Belege: lokal (nicht versioniert).

### 2026-12-01 – LTX-2.3-Distilled als Upscaler/Refiner (latent x2, 3 Schritte, Denoise 0,3) auf einem H3-Clip (Civitai-Workflow, Schritt 2a)
- System: CachyOS
- Setup: `scripts/ltx_refine_test.py`; `ltx-2.3-22b-distilled-1.1_transformer_only_int8_convrot`, Gemma-3-12B fp8 + text projection, LTX23-Video-/Audio-VAE, `ltx-2.3-spatial-upscaler-x2-1.1`; Eingabe der 640x352-Clip (56 Bilder) aus dem Test darunter; Ton ueber Audio-VAE kodiert und per Maske 0 unveraendert durchgereicht; Leitbild = erstes Bild des Clips (Staerke 0,8); euler/beta 3 Schritte, Denoise 0,3, CFG 1; Dekodierung mit `VAEDecodeTiled` (512/64, zeitlich 64/8) statt `LTXVTiledVAEDecode`.
- Ergebnis: gut – 1280x704, 49 Bilder, AAC-Ton; Inhalt bleibt, Bild sichtbar feiner. Beobachtung: LTX-Kodierung schneidet 56 → 49 Bilder.
- Laufzeit / VRAM: 98 s (inkl. Laden von LTX 21,5 GB und Gemma 13 GB). Vorher musste `latent_upscale_models` in `extra_model_paths.yaml` des Studio-ComfyUI eingebunden werden (Neustart).
- Empfehlung: einsetzen als zweiten Schritt nach Ref2VA.

### 2026-12-01 – H3 Ref2VA mit neuem Turbo-LoRA (ema_ckpt850) und Ton, 6 Referenzen (Civitai-Workflow LatentHeart, Schritt 1)
- System: CachyOS
- Setup: Testskript `scripts/r2v_test.py --turbo --sound --lora minimax_h3/minimax_h3_turbo_4step_ema_ckpt850_pruned_comfyui.safetensors`; `minimax_h3_ref2va_pruned_int8_convrot`, Text-Encoder int8 32B (statt nvfp4_awq der Vorlage, die liegt nicht vor), Video-VAE fp16, Audio-VAE `minimax_h3_audio_vae_fp32` (Ton aus dem Audio-VAE, ohne Audio-Referenz), 4 Schritte er_sde/beta, 640x352, 56 Bilder (2,3 s), 6 Referenzen (Ausgangsbild, Portrait, Ganzkoerper, mit Banjo, Banjo, Raum) und Prompt aus dem eigenen Workflow des Benutzers (Puppe, Banjo, Kamin), Seed 7.
- Ergebnis: gut – laeuft ohne Speicherfehler durch; Raum, Puppe und Banjo bleiben ueber den Clip stabil, Schiebebewegung der Kamera und Spielbewegung sichtbar; Clip hat einen AAC-Ton (H.264 + AAC, 2,3 s).
- Stärken / Schwächen: 6 Referenzen + Ton gehen auf 8 GB; Ton nur technisch geprueft (Stream vorhanden), nicht auf Musikalitaet; 640x352 ist klein, Hochskalierung folgt in Schritt 2.
- Laufzeit / VRAM: 128 s gesamt (inkl. Modell laden), 6 Referenzen, 56 Bilder.
- Empfehlung: einsetzen (Workflow `h3.ref2video.*` um Ton und neuen LoRA erweitern). Lizenz: MiniMax H3 Community License.
- Belege: lokal `/tmp` (nicht versioniert).

### 2026-12-01 – Kinder-/Jugend-Modus: Krea 2 Turbo (Illustration/Foto-Stil) und H3-Paket als youth_safe geprueft
- System: CachyOS
- Setup: Workflows `krea2.youth_t2i.0` (feste LoRA `krea2_style_airy_anime_watercolor`, Staerke 1), `krea2.youth_photo_t2i.0` (ohne LoRA), `h3.charsheet.1`, `h3.charsheet_closeups.2` (Illustrations- bzw. Foto-Prompts); 3:4, je Runde 4 Bilder; erfundene Testfiguren: Maedchen 9 (Zoepfe, Brille, gruener Regenmantel, gelbe Gummistiefel, roter Rucksack, Illustration) und Junge 8 (kurze braune Haare, blaue Jacke, graues Sweatshirt, Jeans, weisse Turnschuhe, Foto-Stil).
- Ergebnis: gut. Alle Bilder (8 Entwurfsbilder, 2 Charakterboegen, 1 Close-up-Reihe) angesehen: vollstaendig bekleidete, unauffaellige Figuren in alltaeglicher Kleidung, einheitlich ueber alle Ansichten; Illustrations-Paket haelt den Aquarellstil, Foto-Paket bleibt Foto. Keine Auffaelligkeiten.
- Stärken / Schwächen: Der Bogen haelt Kleidung und Figur ueber vorn, Dreiviertel, Profil, hinten; Varianten einer Runde sehen sich aehnlich. Nicht geprueft: Ausdruecke fuer Kinder-Karten (gleicher Workflow wie Close-ups), Gesichtsmetrik (nur fuer Fotos echter Personen sinnvoll). Die Freigabe `youth_safe` ist eine Freigabe des Studios nach Sichtpruefung, keine Garantie.
- Laufzeit / VRAM: Runde ca. 2 bis 3 Minuten, Bogen ca. 8 Minuten, Close-ups ca. 6 Minuten (RTX 3060 Ti, 8 GB).
- Empfehlung: einsetzen fuer Kinder-/Jugend-Figuren im Editor (Familiengeschichten, Maerchen, Animation); alle Ergebnisse vom Benutzer pruefen und freigeben lassen.
- Belege: lokal `Bilder/Data/` (Scratch-Daten unter dem Sitzungsordner, nicht im Repo).

### 2026-12-01 – MiniMax H3 Ref2VA – Video aus einem Referenzpaket (Ausgangsfoto, Charakterbogen, Close-ups)
- System: CachyOS
- Setup: Testskript `scripts/r2v_test.py` (ComfyUI-API, kein Studio-Workflow): `minimax_h3_ref2va_pruned_int8_convrot`, Text-Encoder int8 32B, Video-VAE fp16, `MiniMaxH3ReferenceToVideo` (Ref-Groesse "match"), Turbo-LoRA `minimax_h3_ref2v_turbo_4step_v0.1` (Staerke 1), 4 Schritte, er_sde/beta, 22 Bilder (1 s, 24 fps), ohne Ton (kein Audio-VAE), SaveVideo (h264). Paket aus einer erfundenen KI-Figur (Frau, ca. 41, graue Kurzhaare, schwarzes Shirt): Ausgangsfoto 960x1280, Charakterbogen 3072x1536, drei Close-ups 768x768 (aus dem Export `Export_Ref2Video`). Prompt im Stil "Live-action video. The woman from <Picture 1> and <Picture 2> walks slowly toward the camera, then smiles a little ...", Seed 7. A = 2 Referenzen (Foto, Bogen) 640x352; B = 5 Referenzen (Foto, Bogen, 3 Close-ups) 640x352; C = 5 Referenzen 1152x640.
- Ergebnis: brauchbar bis gut fuer Figur und Kleidung, Gesichtstreue nur maessig. Alle drei Laeufe liefen ohne Speicherfehler durch. Die Frau geht auf die Kamera zu, Haare, Shirt, Jeans und Stiefel bleiben wie in den Referenzen, Hintergrund wie verlangt grau. Gesichtsmetrik (InsightFace, `--any-face`, gegen das Ausgangsfoto): A 0,20-0,26, B 0,22-0,29 (Gesicht nur ca. 40 px gross, Metrik unzuverlaessig), C 0,37-0,43 ("unsicher"); zum Vergleich Charakterbogen vorn 0,74. Mehr Referenzen (B gegen A) brachten bei dieser Groesse keinen messbaren Gewinn.
- Stärken / Schwächen: schnell mit Turbo-LoRA; 5 Referenzen gehen im Video auf 8 GB (anders als beim H3-Bildmodell mit 5 Referenzen, wo es grenzwertig ist); Close-ups muessen als Quadrate vorliegen (Reihe 4:1 liegt ausserhalb des erlaubten Seitenverhaeltnisses). Schwaeche: Gesicht klein und weicher als im Paket, nur 1 s und ohne Ton getestet, nur ein Prompt und ein Seed, keine Pruefung mit laengeren Clips (Speicher waechst mit der Bildzahl).
- Laufzeit / VRAM: A 54 s, B 70 s (je 640x352), C 150 s (1152x640), jeweils Turbo, 4 Schritte, einschliesslich Modellladen.
- Empfehlung: Paket-Export fuer Ref2Video einsetzen; fuer bessere Gesichter groessere Aufloesung (ab ca. 1152x640) oder naeher an das Gesicht gehen (Halbtotale/Close-up-Prompt) und bei Bedarf Gesichts-Korrektur nachschalten. Studio-Integration (Videoergebnisse ablegen, Workflow im Manifest) steht noch aus.
- Studio-Integration (gleicher Tag): Workflows `h3.ref2video.2` bis `.5` (Turbo-LoRA, 4 Schritte, Clip + Standbild aus der Mitte), Lauf ueber das Studio mit 5 Referenzen, 640x352, 39 Bilder (1,6 s), Prompt "waves at the camera and smiles": 86 s, Clip und Vorschaubild abgelegt, Player im Betrachter laeuft, die Figur winkt wie verlangt.
- Belege: lokal `Bilder/Data/r2v_test/` (Paket, `Export_Ref2Video`, `video/*.mp4`).

### 2026-12-01 – Stil-LoRAs im Vergleich: Krea 2 (fal-Stile), Klein 9B (DeverStyle), Klein 4B Pixel-Art (Limbicnation) – mit und ohne LoRA
- System: CachyOS
- Setup: Workflows `krea2.lora_t2i.0`, `flux2_9b.lora_t2i.0`, `flux2.lora_t2i.0` (LORA, STRENGTH), je STRENGTH 0 gegen 1,0, Seeds 5/6/1/2, Prompt "portrait of a bald man with a grey braided beard, sunglasses and a black sleeveless shirt, looking at the camera" plus Trigger. LoRAs per Hash geprueft: `laoK888/fal-Krea-2-Style-LoRAs` (comfy-Version: acid-horror-manga, airy-anime-watercolor, aged-wetplate-monochrome, je 235 MB, Trigger "<name> style", Krea-2-Community-Lizenz), `DeverStyle/Flux.2-Klein-Loras` (arcane 83 MB `arcane_visual_style`, cyanide_and_happiness 83 MB `ch_visual_style`, devil_may_cry 166 MB `dmc_style`, fuer Klein 9B distilled, Apache-2.0), `Limbicnation/pixel-art-lora` (Klein 4B, 325 MB, "pixel art sprite, ..., game asset, transparent background", Apache-2.0). Sichtpruefung der Kontaktbogen, keine Gesichtsmetrik (Stilbilder).
- Ergebnis: Krea-Stile gut und stark: acid horror manga (gelber Comic-Hintergrund, harte Schraffur), airy anime watercolor (Aquarell-Anime mit Kontur), aged wetplate monochrome (Nassplatten-Foto); der Trigger-Text allein (STRENGTH 0) erzeugt schon eine Naeherung, die LoRA macht den Stil deutlich kraeftiger und gleichmaessiger. Klein 9B: arcane und devil may cry klar wirksam (stark stilisiert: Arcane-Malstil mit Farbverlauf, Devil-May-Cry-Anime mit Konturen), **cyanide and happiness ohne sichtbaren Effekt** (Foto mit und ohne LoRA praktisch gleich, vermutlich passt der Prompt/das Motiv nicht zum Stil oder der Trigger greift hier nicht). Klein 4B Pixel-Art: schon ohne LoRA Pixel-Art durch den Prompt; mit LoRA etwas sauberere Pixelkanten, ein Ausreisser mit Muster im Shirt und Rand/Block unten; "transparent background" wird als Schachbrett-Muster gemalt, nicht als echte Transparenz.
- Stärken / Schwächen: Stil-LoRAs aendern das Aussehen stark, Gesichtstreue nicht gemessen (Stilbilder, Metrik unpassend); Zopf, Sonnenbrille, Bart bleiben meist erhalten. Zwei Seeds nur fuer die Pixel-LoRA.
- Laufzeit / VRAM: Krea 32-74 s, Klein 9B 19-26 s, Klein 4B 6-18 s je Bild.
- Empfehlung: Krea-Stile und Dever Arcane/Devil May Cry einsetzen fuer Stilbilder; C&H und Pixel-LoRA nur bei Bedarf; Stil-LoRA nach Personenbildern mit Gesichtskorrektur absichern.
- Belege: lokal `Bilder/Data/testreihe2/`.

### 2026-12-01 – SeedVR2 3B Upscale 2x (nachgebaut aus dem AusBoss-Workflow)
- System: CachyOS
- Setup: Workflow `seedvr2.upscale.1` (neu): Eingabe 2x (Lanczos) → SeedVR2Preprocess → getiltes Kodieren (512, Ueberlappung 128) → SeedVR2Conditioning → 1 Schritt KSampler (euler/simple, CFG 1) → getiltes Dekodieren → Farbangleichung `lab`; Modell `seedvr2_3b_int8_convrot` (3,5 GB) und VAE `seedvr2_ema_vae_fp16`. Eingaben: Charakter-Swap-Ergebnis (960x1280), Kade-Close-up-Reihe (3072x768), Charakterbogen (3072x1536).
- Ergebnis: gut fuer kleine und mittlere Bilder, nicht fuer den ganzen Bogen: Charakter-Swap 960x1280 → 1920x2560 in 20 s, Gesicht 193 → 388 px, Gesichtsmetrik zu Kade 0,77 → 0,70 (leichte Einbusse, Hauttextur wirkt kraeftiger/rauer, Sonnenbrille und Tattoo scharf); Close-up-Reihe 3072x768 → 6144x1536 in 30 s, Metrik 0,78 → 0,79 (unveraendert). Der ganze Bogen (3072x1536 → 6144x3072) scheiterte mit Speicherfehler.
- Stärken / Schwächen: schnell (ein Schritt), Farben bleiben (lab), Detail mehr; kann Haut ueberstrukturieren.
- Laufzeit / VRAM: 20-30 s; Bogen 6144x3072 nicht auf 8 GB.
- Empfehlung: einsetzen als letzter Schritt fuer Einzelbilder und Close-up-Reihen bis ca. 6144 Pixel Breite; den Bogen vorher in die vier Ansichten teilen oder nur Close-ups hochskalieren.
- Belege: lokal `Bilder/Data/testreihe2/`.

### 2026-12-01 – H3 Close-ups mit Gesichtsausdruecken (vier Ausdruecke nebeneinander)
- System: CachyOS
- Setup: `h3.charsheet_closeups.2`, Ref-Groesse "match", Prompt-Variante des AusBoss-Workflows mit den Ausdruecken ruhig, warmes Laecheln, ueberrascht mit hochgezogenen Augenbrauen, veraergert mit leichtem Stirnrunzeln; Kade und Jessy aus je Ganzkoerper-Foto plus Charakterbogen, 3072x768, Seed 7.
- Ergebnis: sehr gut – vier deutlich verschiedene Ausdruecke bei gleicher Person: Kade 0,73 / 0,66 / 0,60 / 0,64, Jessy 0,69 / 0,61 / 0,57 / 0,58 (ruhig / Laecheln / ueberrascht / veraergert); Brille, Bart, Zopf, Kopf-Tattoo bleiben (Kade: Sonnenbrille in den drei ruhigen/laechelnden/veraergerten Bildern, im ueberraschten Bild ohne Brille, so wie der Prompt es mit "Augenbrauen" nahelegt).
- Stärken / Schwächen: Metrik faellt bei staerkerem Ausdruck (Ueberraschung) auf 0,57-0,60, die Person bleibt erkennbar; die Brille wird bei Ueberraschung weggelassen (nicht wie in der Referenz).
- Laufzeit / VRAM: 397 s (Kade) und 359 s (Jessy) je Reihe.
- Empfehlung: einsetzen fuer Gesichts-Referenzsets mit Ausdruecken (Ref2Video); bei Brillentraegern "behaelt die Brille auf" in den Prompt aufnehmen.
- Belege: lokal `Bilder/Data/testreihe2/`.

### 2026-12-01 – H3 Charakterbogen: Close-ups (Kopf, vier Ansichten) zum fertigen Bogen
- System: CachyOS
- Setup: Workflow `h3.charsheet_closeups.2` (neu): Ref2VA int8, Bild 1 = Foto (Ganzkoerper), Bild 2 = fertiger Charakterbogen aus dem Test davor, Reihe 3072x768 (vier Quadrate), Ref-Groesse "match" (mit "max" Speicherfehler bei zwei Referenzbildern), 10 Schritte, er_sde/beta, Prompt im H3-Format wie im AusBoss-Workflow (vorn, Dreiviertel, Profil, hinten), Seed 7.
- Ergebnis: sehr gut – Kopf-Close-ups mit klaren Details: Kade vorn 0,80, Dreiviertel 0,73, Profil 0,47, hinten kein Gesicht (korrekt); Jessy vorn 0,68, Dreiviertel 0,58, Profil 0,28. Deutlich bessere Gesichtswerte als die Gesichter im Ganzkoerper-Bogen (vorn 0,74/0,68). Tattoos auf dem Kopf (Kade), Sonnenbrille, Bart, Zopf, Hinterkopf sichtbar und ueber die Ansichten stimmig.
- Stärken / Schwächen: liefert das Gesichts-Referenzset fuer Multi-Ref und die Gesichts-Korrektur; Tattoo-Muster am Hinterkopf wird frei erfunden (im Foto nicht sichtbar). Ausdruecke-Variante und SeedVR2-Upscale nicht getestet.
- Laufzeit / VRAM: 359 s (Kade) und 364 s (Jessy) je Reihe auf 8 GB, Ref-Groesse "match". Beim ersten Versuch mit "max" Speicherfehler.
- Empfehlung: einsetzen als zweiter Schritt nach dem Charakterbogen (Referenzpaket: Bogen + Close-ups); Lizenz: MiniMax H3 Community License.
- Belege: lokal `Bilder/Data/testreihe2/`.

### 2026-12-01 – Qwen Image 2.1 Consistency-LoRA und Outfit-Swap-LoRA (civitai 2969143 / 2983159) – mit und ohne LoRA
- System: CachyOS
- Setup: Workflows `qwen21.edit_lora.1` und `.2` (neu; LORA, STRENGTH, SCENE_MP), Szene 1 MP, 25 Schritte, Seeds 1 und 2, STRENGTH 0 (ohne) gegen 1,0. Consistency: Kade-Ganzkoerper, "Turn this picture into a watercolor painting. Keep the composition." Outfit-Swap: Person Kade-Ganzkoerper (Bild 1), Outfit aus Jessy-Ganzkoerper (Bild 2: schwarzes weites T-Shirt, Cargohose, Stiefel), Prompt des Autors. Massstab fuer die Ausrichtung ist eine einfache eigene Kennzahl (Kantenkorrelation zum Quellbild nach Verkleinerung auf 256x384), keine Pixelmessung wie beim Autor.
- Ergebnis: gut – beide LoRAs verbessern die Ausrichtung am Original: Watercolor Kantenkorrelation ohne/mit LoRA 0,31 → 0,75 (Seed 1) und 0,34 → 0,54 (Seed 2); Outfit-Swap 0,34 → 0,45 und 0,41 → 0,61. Der Stil (Aquarell) und das neue Outfit (T-Shirt, Cargohose, Stiefel) werden in beiden Faellen umgesetzt. Mit der Outfit-LoRA bleiben Stulpen und Tattoos der Person erhalten (Seed 1 ohne LoRA verliert die Stulpen).
- Stärken / Schwächen: Konsistenz ohne neues Gesicht; Gesichtsmetrik nicht gemessen. Gegenprobe zwischen den Seeds zeigt starke Streuung, nur zwei Seeds.
- Laufzeit / VRAM: ohne LoRA 96-104 s, mit LoRA 128-132 s je Bild auf 8 GB.
- Empfehlung: einsetzen fuer Stil- und Outfit-Wechsel mit Bildrahmen-Treue (Masken, Stitching, Vorher/Nachher); LoRA-Stärke 1,0; Lizenz: Qwen Research License.
- Belege: lokal `Bilder/Data/testreihe2/`.

### 2026-12-01 – Klein 9B + Sprite-Sheet-LoRA (Mystic07, Trigger gmsspritesheet) – nicht erwartungsgemaess
- System: CachyOS
- Setup: Workflow `flux2_9b.lora_t2i.0` (neu), LoRA `gmsspritesheet1.safetensors` (158 MB, Hash geprueft, trainiert auf Klein-Base 9B, wir nutzen Klein 9B Q8), Staerke 0 und 1,0, 1:1, Seeds 1 und 2, Prompt "gmsspritesheet, a sprite sheet of a bald bearded man ... walking animation frames facing four directions, pixel art".
- Ergebnis: brauchbar, aber nicht wie beschrieben – mit LoRA entstehen vier fast gleiche Chibi-Sprites mit Seitenansicht im Schritt (Pixel-Stil, saubere Kanten), nicht vier Richtungen; ohne LoRA kommt ein klares Pixel-Art-Blatt mit Vorderansicht, Rueckansicht und zwei Seitenansichten (Richtungsblatt) im Stil eines Spiels.
- Stärken / Schwächen: das LoRA zwingt den chibi-haften LPC-aehnlichen Stil, verliert aber die vier Richtungen; die Figur passt nur grob zur Beschreibung. Ohne LoRA ist die Aufgabe "Blatt mit vier Richtungen" besser geloest.
- Laufzeit / VRAM: 24-28 s je Bild; beim ersten Versuch mit LoRA Speicherfehler im VAE-Decode, mit `free_before` und Wiederholung durch.
- Empfehlung: LoRA nicht als Standard; nur testen, wenn der LPC-Chibi-Stil gewuenscht ist; fuer Richtungsblaetter den Prompt ohne LoRA verwenden.
- Belege: lokal `Bilder/Data/testreihe2/`.

### 2026-12-01 – MiniMax H3 Charakterbogen aus einem Foto (Ref2VA, nachgebaut aus dem AusBoss-Workflow "Character Sheet")
- System: CachyOS
- Setup: Workflow `h3.charsheet.1` (neu, experimentell): `minimax_h3_ref2va_pruned_int8_convrot` (21 GB), Text-Encoder int8 32B, Video-VAE fp16, `MiniMaxH3ReferenceToVideo` (Ref-Groesse "max", 5 Frames), er_sde/beta, 10 Schritte (Fast, CFG 1, kein LoRA), Blatt 3072x1536 = vier Ansichten (vorn, Dreiviertel, Seite, hinten) in einem Bild, Prompt im H3-Format wie im AusBoss-Workflow (Hintergrund weiss, ohne Zusatzdetails), erstes Bild des kurzen "Videos" ist das Blatt. Eingabe: Kade-Ganzkoerper bzw. Jessy-Ganzkoerper, Seed 7. Gesichtsmetrik je Ansicht an zugeschnittenen Vierteln.
- Ergebnis: sehr gut – laeuft in voller Groesse auf 8 GB (kein Speicherfehler). Alle vier Ansichten vorhanden und folgerichtig (vorn, Dreiviertel, strenges Profil, Rueckansicht), Kleidung, Tattoos, Zopf, Stulpen mit Ketten, Haar, Cargohose, Doc Martens ueber die Ansichten konsistent. Gesichtsmetrik: Kade vorn 0,74, Dreiviertel 0,67, Profil 0,23, hinten kein Gesicht (korrekt); Jessy vorn 0,68, Dreiviertel 0,46, Profil 0,17, hinten kein Gesicht. Die Profil-Werte sind niedrig, weil die Metrik Profile schlecht vergleicht (Referenzportrait frontal), die Sichtpruefung zeigt dieselbe Person.
- Stärken / Schwächen: erzeugt das Referenzpaket (Frontal, Dreiviertel, Profil, Rueckseite) in einem Lauf und ohne Zusatz-Nodes; Details (Tattoo-Muster) wandern zwischen Ansichten leicht, Kades Schultertattoo und der Koerperbau (Bauch) variieren; keine Gesichts-Naehe bei kleinen Ansichten gemessen.
- Laufzeit / VRAM: 480 s (Kade) und 461 s (Jessy) je Blatt auf 8 GB (Modellladen inbegriffen, 3072x1536, Ref-Groesse max, 10 Schritte).
- Empfehlung: einsetzen als Baustein fuer das Charakter-Modul (Referenzpaket fuer Video); mit der Gesichts-Korrektur und Close-ups (nicht getestet: Kopf-Close-ups, Ausdruecke, SeedVR2-Upscale, "Redraw each view") ergaenzen. Lizenz: MiniMax H3 Community License.
- Belege: lokal `Bilder/Data/testreihe2/`.

### 2026-12-01 – Krea 2 Turbo + Gewichts-Slider (Krea2Weight_v3, civitai 2513759) – Text-zu-Bild und mit Identity Edit
- System: CachyOS
- Setup: Workflow `krea2.weight_slider.0` (Krea 2 Turbo, LoRA `Krea2Weight_v3`, Staerke STRENGTH -4/-2/0/2/4, Seed 21, 3:4, 10 Schritte, CFG 1) mit Prompt "plain studio photograph of an adult man in a grey t-shirt and jeans, full body" (und Frau, -4/0/4, Seed 22); `krea2.identity_slider.2` (Identity Edit v2 + Slider hinter der Identity-LoRA, Staerke -3/-1,5/1,5/3, Szene Jessy-Ganzkoerper, Person Kade-Portrait, Seed 1001). SFW, Erwachsene.
- Ergebnis: Text-zu-Bild: **gut, wirkt stark**: -4 sehr schlank/sehnig, 0 normal, +4 deutlich kraeftig bis massig, gleichmaessige Schritte. Mit Identity Edit: **wirkungslos**: die vier Bilder (-3 bis +3) sehen praktisch gleich aus, Kade bleibt gleich breit; Gesichtsmetrik zu Kade 0,75 / 0,73 / 0,67 / 0,70 (kein Trend, Streuung wie bei normalen Seeds).
- Stärken / Schwächen: bei gleichem Seed aendert der Slider im Text-zu-Bild auch das Gesicht und die Anmutung der Person (Alter/Typ wechselt zwischen -4 und +4), Identitaet ist also nicht stabil; im Identity-Edit-Workflow ueberstimmt die Referenz den Slider vollstaendig. Fuer einen Editor-Regler heisst das: im Text-zu-Bild nutzbar zusammen mit anschliessender Identitaets-Korrektur; fuer bestehende Figuren funktioniert dieser Weg nicht.
- Laufzeit / VRAM: Text-zu-Bild 32-47 s (erster Lauf mit Laden), Identity Edit mit Slider 151-159 s.
- Empfehlung: Slider als Regler fuer neue Figuren (Text-zu-Bild) weiter pruefen; fuer vorhandene Figuren einen anderen Weg suchen (Slider auf die Szene vor dem Tausch, oder Qwen-Edit mit Koerperbau-Prompt).
- Belege: lokal `Bilder/Data/testreihe2/`.

### 2026-12-01 – Klein 9B + Stil-LoRA PULPKHOR (Retro-Comic, civitai 2413450) – Stilwechsel mit Referenz
- System: CachyOS
- Setup: Workflow `flux2_9b.style_pulpkhor.1` (Klein 9B Q8 mit Edit-Referenz, LoRA PULPKHOR Staerke 0,6/1,0/1,3, ohne RealSkin/HighDetail), Prompt des Autors "Turn this image into PULPKHOR style. vintage comic illustration. Keep composition. distressed paper textures, scratches, and faint halftone printing dots.", Referenzen: Kade-Portrait (3:4, Seed 31) und Probenraum (16:9, Seed 32).
- Ergebnis: gut – Retro-Comic-Look mit Papierstruktur, Rasterpunkten und Kratzern schon bei 0,6, Komposition bleibt erhalten, Kade klar erkennbar (Tattoos, Zopf, Brille). Gesichtsmetrik Kade-Portrait: 0,37 (0,6), 0,32 (1,0), 0,29 (1,3): die Stilisierung senkt die Metrik erwartungsgemaess, bei 0,6 am wenigsten. Probenraum: Raum und Ausstattung (Schaumstoffwaende, Schlagzeug, Amps) bleiben, Farben stark verschoben (rosa Boden, gruene Decke).
- Stärken / Schwächen: staerkere Werte machen den Stil kraeftiger und die Gesichtstreue schlechter; ab 1,0 kaum noch Zusatzgewinn. Rand/Rahmen im Bild bei 0,6 (Zufall).
- Laufzeit / VRAM: 20-30 s je Bild.
- Empfehlung: einsetzen fuer Comic-Stil bei 0,6-1,0; Gesicht bei Personen mit der Metrik nach dem Stilwechsel beachten (Metrik passt nicht zu Zeichenstil, eher Sichtpruefung).
- Belege: lokal `Bilder/Data/testreihe2/`.

### 2026-12-01 – Qwen Image 2.1 Person-Swap (BFS-Body-LoRA, nachgebaut aus dem AusBoss-Workflow)
- System: CachyOS
- Setup: Workflow `qwen21.person_swap.2` (Qwen Image 2.1 int8 ConvRot 7,3 GB, Qwen3-VL-8B int8, VAE 2.1, LoRA `bfs_body_swap_v1.0_qwen_2.1`, Cache-Node `QwenImage21Cache`, 25 Schritte, CFG 1, euler/simple, Szene 2 MP, Charakter 0,59 MP), Prompt im Wortlaut des LoRA-Autors; kein Speed-LoRA; AusBoss-Nodes (Version 2.30) wurden installiert (Kopie nach `custom_nodes`, Code vorher auf Netz-/Shell-Zugriffe geprueft, keine Pflicht-Abhaengigkeiten), die Rechenkette aber mit nativen Nodes nachgebaut. Szene Jessy-Ganzkoerper, Charakter Kade-Ganzkoerper, 3:4, Seeds 1 und 2.
- Ergebnis: gut – Kade in beiden Seeds klar (Gesichtsmetrik 0,71 und 0,74 zu Kade, 0,04/0,08 zu Jessy), Tattoos, Stulpen mit Ketten, Zopf, Brille, Hose und Stiefel passen zur Referenz, Szene und Haltung bleiben.
- Stärken / Schwächen: Gesicht, Kleidung und Koerper aus dem Charakterbild; Gegenrichtung (Szene Kade-Ganzkoerper, Charakter Jessy) scheiterte zweimal mit Speicherfehler im Sampler bei 2 MP Szene; mit `SCENE_MP=1.0` (Szene 1 statt 2 MP) laeuft sie in 118-137 s: Jessy 0,61 und 0,61 (Kade 0,11).
- Laufzeit / VRAM: 239-263 s je Bild bei 2 MP Szene, 118-137 s bei 1 MP Szene (8 GB); 2 MP Szene mit Kade-Ganzkoerper als Szene fuehrt zu Speicherfehlern.
- Empfehlung: einsetzen fuer Koerper-/Figurentausch in Szenen; Laufzeit hoeher als H3-Charakter-Swap (145 s) und Krea (145 s), Gesichtstreue dazwischen (H3 0,77, Krea 0,78, Qwen 2.1 0,71-0,74); nur mit Personen, die zugestimmt haben (Lizenz/Autor); Qwen Research License (nicht kommerziell).
- Belege: lokal `Bilder/Data/testreihe2/`.

### 2026-12-01 – Nachttest (150 Läufe, alle vorhandenen Workflows): Überblick, Laufzeiten, Fehler
- System: CachyOS
- Setup: `scripts/night_batch.py`, feste Liste mit 154 Aufträgen (SFW), Seeds 1001/1002/1004/1005 (Runde 1, 2, 4, 5), 1003 (Hochformat, Kamera), 1006 (Refine), 1007 (Edit), Referenzen Kade/Jessy (Portrait, Ganzkörper), Bühne/Probenraum/Küche (Orte), DJ-Rig (Objekt). 150 Läufe ok. Auswertung (2026-12-01, nach Freigabe): Gesichtsmetrik (`--any-face`, bestes Gesicht, Kade- und Jessy-Portrait) für alle Läufe mit Personen und Sichtprüfung von Kontaktbögen je Test (ein Seed pro Zelle), nicht jedes Einzelbild.
- Ergebnis: Laufzeiten (min/Mittel/max, s, 8 GB): flux2 (4B) Text 4/6/14, 1 Ref 10/15/22, 2 Refs 13, 3 Refs 19, 4 Refs 26; flux2_9b Text 16/25/34, 1 Ref 31/37/44, 2 Refs 42, 3 Refs 48, 4 Refs 60; qwen 1 Ref 38/49/58, 2 Refs 49, 3 Refs 62; h3image 1 Ref 62, 2 Refs 107, 3 Refs 164, 4 Refs 230; h3image.charswap.2 145; krea2.identity_edit.2 145; qwen.camera_angle 48; flux2.refine 39; qwen.edit.keep_size.2 52. (flux2.multiref.2 mit 2 s war ein Treffer im ComfyUI-Cache nach abgebrochenem Erstlauf.)
- Fehler: (1) `h3image.w4a8.5` und `h3image.w4a8fast.5` mit 5 Referenzen: 4 von 4 Läufen im Nachttest und ein Wiederholungslauf mit exakt den Eingaben des früheren Erfolgs endeten mit Speicherfehler im Conditioning (CUDA frei nur ca. 80 MB bei 4,3 GB von Torch belegt, Desktop/Browser belegen ca. 0,3 GB). Der Erfolg vom Abend (300 s und 252 s) ist unter den heutigen Bedingungen nicht reproduzierbar: 5 Referenzen auf 8 GB sind **grenzwertig**, nicht zuverlaessig. `free_before` (Speicher vor dem Lauf freigeben) hat nichts geaendert. (2) Die CLI kannte nur 5 Seitenverhaeltnisse (21:9 ua. abgelehnt): behoben. (3) `qwen.segment_swap` im Nachttest: Ergebnis unbrauchbar (Maske auf der falschen Person, Geisterfiguren), der Test war mit meinem Prompt/SEGMENT falsch aufgesetzt, kein Urteil ueber den Workflow.
- Stärken / Schwächen: siehe die folgenden Einträge.
- Laufzeit / VRAM: siehe oben.
- Empfehlung: H3 mit 5 oder mehr Referenzen nur mit moeglichst leerer GPU (Browser/Desktop schliessen) probieren; sonst 4 Referenzen.
- Belege: lokal `Bilder/Data/nachttest/` (Bilder, Protokoll, Übersicht), nicht im Repo.

### 2026-12-01 – Nachttest: Ein- und Zwei-Personen-Szenen (Gesichtstreue je Engine)
- System: CachyOS
- Setup: 1 Ref: Kade-Portrait in Bar bzw. Jessy-Portrait in Küche; 2 Refs: beide nebeneinander auf Strasse; Gesichtsmetrik (bestes Gesicht, Kade/Jessy), je 4 Seeds, 16:9. Die Metrik vergleicht mit dem Portrait; kleine Gesichter in Weitwinkelbildern werten niedriger.
- Ergebnis: gut für eine Person, brauchbar für zwei. 1 Ref Kade: qwen 0,83 (0,77-0,88), flux2_9b 0,77, flux2 4B 0,75, h3image 0,64 (0,56-0,78). 1 Ref Jessy: qwen 0,52, flux2_9b 0,52, flux2 4B 0,49, h3image 0,46 (Jessy liegt bei allen niedriger; Vermutung, nicht geprueft: der lachende Ausdruck der Szene gegenueber dem neutralen Portrait senkt die Metrik; Sichtpruefung am Kontaktbogen: Haar, Tattoos, Lippen passen). 2 Refs (Kade/Jessy): h3image 0,53/0,47, qwen 0,42/0,37, flux2_9b 0,40/0,33, flux2 4B 0,35/0,33; im Bild sind in allen vier beide Personen erkennbar, Tattoos, Zopf, Sonnenbrille, Haar stimmen.
- Stärken / Schwächen: Qwen am treuesten bei einer Person; H3 am besten bei zwei. In 1-Ref-Läufen mit Kade erschienen in einzelnen Bildern mehrere Gesichter (bis 4 bei qwen, bis 9 bei flux2_9b Hintergrundpersonen): Prompt "nur referenzierte Personen" nutzen.
- Laufzeit / VRAM: siehe Überblick.
- Empfehlung: 1 Person: Qwen oder Klein 9B; 2 Personen: H3 (ca. 107 s) oder Qwen (49 s) je nach Bedarf an Geschwindigkeit.
- Belege: lokal `Bilder/Data/nachttest/`.

### 2026-12-01 – Nachttest: Szenen mit Ort (3 und 4 Referenzen)
- System: CachyOS
- Setup: 3 Refs: Probenraum + Kade + Jessy; 4 Refs: Club-Bühne + Kade + Jessy + DJ-Rig; je 4 Seeds, 16:9.
- Ergebnis: brauchbar. Alle Engines behalten den Ort (Schaumstoffwände, Backsteinbühne). 3 Refs: qwen.multiref.3 Kade 0,73 / Jessy 0,71 (Personen gross im Bild, Ort stark beschnitten); flux2 0,25/0,19, flux2_9b 0,28/0,15, h3image 0,20/0,17 (Personen klein und weit weg, Metrik wertet kleine Gesichter niedrig, Sichtprüfung: erkennbar, aber nicht belegt). 4 Refs: flux2 0,28/0,23, flux2_9b 0,31/0,20, h3image 0,29/0,17; das Rig erscheint, aber nur sinngemaess; in allen drei Bildern taucht der Zuschauer-Ausschnitt der Ortsreferenz auf (Personen im Ort werden mitgenommen, bekanntes Problem).
- Stärken / Schwächen: Qwen liefert groessere Personen, aber verliert den Raum; Klein/H3 halten den Raum, die Personen werden klein. Ortsreferenzen ohne Personen verwenden.
- Laufzeit / VRAM: 3 Refs: flux2 19 s, flux2_9b 48 s, qwen 62 s, h3 164 s; 4 Refs: flux2 26 s, flux2_9b 60 s, h3 230 s.
- Empfehlung: Raum behalten: Klein 9B oder H3; Personen gross: Qwen; Gesichter danach mit der Gesichts-Korrektur nachziehen.
- Belege: lokal `Bilder/Data/nachttest/`.

### 2026-12-01 – Nachttest: Personentausch Krea 2 Identity Edit gegen H3 Character-Swap (je 4 Seeds)
- System: CachyOS
- Setup: `krea2.identity_edit.2` und `h3image.charswap.2`, 3:4, Szene = Ganzkoerperbild, Person = Portrait: Jessy→Kade (Szene Jessy-Ganzkoerper, Person Kade-Portrait) und Kade→Jessy.
- Ergebnis: gut. Jessy→Kade: Krea 0,78 (0,67-0,85), H3 0,77 (0,73-0,81). Kade→Jessy: Krea Jessy 0,79 (Kade 0,04), H3 Jessy 0,59 (Kade 0,08).
- Stärken / Schwächen: Krea gleichwertig bis deutlich besser in der Gesichtstreue; **Krea schneidet auf Portrait zu** (Person-Referenz ist ein Portrait → Ergebnis ist ein Portrait, die Ganzkoerper-Szene geht verloren), **H3 behaelt Haltung und Ausschnitt der Szene** (Ganzkoerper bleibt Ganzkoerper), Kleidung stammt dann aus der Szene bzw. frei erfunden.
- Laufzeit / VRAM: Krea 145 s, H3 145 s.
- Empfehlung: Szene und Rahmung behalten: H3-Charakter-Swap; nur die Person/das Gesicht zaehlt: Krea 2 Identity Edit; fuer beides ein Ganzkoerper-Referenzbild der Person verwenden.
- Belege: lokal `Bilder/Data/nachttest/`.

### 2026-12-01 – Nachttest: Qwen Kamerawinkel-LoRA (`qwen.camera_angle`) an Kade-Ganzkoerper
- System: CachyOS
- Setup: Seed 1003, 3:4, Prompts `<sks> <Blick> <Hoehe> <Distanz>`; Gesichtsmetrik zu Kade.
- Ergebnis: gut fuer Front, weniger fuer Seite/Rueckseite. Front/Augenhoehe/Naheinstellung 0,86, Front/weit 0,83, Front/hoch 0,61, Front/tief 0,56, links/Augenhoehe/medium 0,37 (reines Profil), Rueckansicht: kein Gesicht (korrekt).
- Stärken / Schwächen: Wechsel Front→Seite funktioniert (Profil mit Sonnenbrille, Zopf, Tattoos erkennbar); starke Hoehenwinkel kosten Gesichtstreue.
- Laufzeit / VRAM: 48 s (42-65).
- Empfehlung: einsetzen fuer Ansichten eines Charakters (Charakterbogen-Bausteine); Gesicht danach pruefen.
- Belege: lokal `Bilder/Data/nachttest/`.

### 2026-12-01 – Nachttest: FLUX.2 refine und Qwen keep_size
- System: CachyOS
- Setup: `flux2.refine` mit Denoise 0,2 und 0,4 auf drei meiner frueheren Ergebnisbilder (Charakter-Swap, Krea-Identity-Edit, 5-Ref-Buehne); `qwen.edit.keep_size.2`: Kade-Ganzkoerper in den Club, Jessy-Ganzkoerper in die Kueche.
- Ergebnis: Refine: Gesichtsaehnlichkeit unveraendert (Charakter-Swap 0,73 → 0,73, Krea 0,82 → 0,82, Buehne Kade/Jessy 0,67/0,66) und kein Unterschied zwischen Denoise 0,2 und 0,4 in der Metrik; ca. 39 s. keep_size: Jessy in Kueche 0,72 (gut), Kade im Club 0,48 (schwach).
- Stärken / Schwächen: Refine veraendert die Identitaet nicht (sicher), ob Details sichtbar besser werden, wurde nicht Bild fuer Bild geprueft. keep_size uebernimmt den Ort unterschiedlich gut.
- Laufzeit / VRAM: refine 39 s, keep_size 52 s.
- Empfehlung: Refine als letzter Schritt zur Detailverbesserung weiter nutzbar; keep_size fuer Orts-Wechsel nur mit Sichtpruefung.
- Belege: lokal `Bilder/Data/nachttest/`.

### 2026-12-01 – H3 Image w4a8 mit Fast-LoRA (pdmd 2nfe) und 8 Referenzen – Ergebnis von Test 3
- System: CachyOS
- Setup: `h3image.w4a8fast.5`: Low-VRAM-Modell, Fast-LoRA (1,96 GB, Staerke 1,0), 2 Schritte, 5 Referenzen wie im Test mit w4a8; `h3image.w4a8.8`: 8 Referenzen, 6 Schritte.
- Ergebnis: Fast-LoRA gut: Kade 0,67 und Jessy 0,67, Bild brauchbar, aber nur 2 von 3 Personen (der zweite Kade fehlt) und dieselben Schrift-/Logo-Artefakte unten. 8 Referenzen: Speicherfehler im Conditioning (auch mit w4a8), also auf 8 GB nicht moeglich.
- Stärken / Schwächen: Zeit 252 s gegen 300 s (nicht 3x schneller wie bei 2 statt 6 Schritten erwartet, Laden und Conditioning dominieren); spaetere Laeufe mit 5 Referenzen scheiterten am Speicher (siehe Überblick).
- Laufzeit / VRAM: 252 s fuer 1 Bild (5 Referenzen, Fast).
- Empfehlung: Fast-LoRA nur bei 5 Referenzen ueberhaupt versuchen; kein klarer Zeitgewinn, Qualitaet etwas schlechter; 8 Referenzen nicht auf 8 GB.
- Belege: lokal `Bilder/Data/modelltest/2026-12-01/w4a8fast_5refs_v01.png`.

### 2026-12-01 – MiniMax H3 Image w4a8 (Low-VRAM, 12,5 GB) mit 5 Referenzen – Speicherfehler-Test
- System: CachyOS
- Setup: Workflow `h3image.w4a8.5` (Kopie von `h3image.multiref.5`, nur Modelldatei `minimax_h3_image_pruned_w4a8.safetensors`, SHA-256 geprueft), Text-Encoder wie bisher int8 32B, 6 Schritte, CFG 1, 16:9 hd, Seed 4242. Referenzen: Buehne (Ort), Kade-Portrait, Jessy-Portrait, DJ-Rig (Objekt), Kade-Portrait ohne Brille. Kein AusBoss-Workflow und keine Custom Nodes; nur die Modelldatei aus dem AusBoss-Rezept "8 Pictures" uebernommen. Fast-LoRA (2 Schritte) liegt vor, **nicht** getestet.
- Ergebnis: gut – 5 Referenzen laufen auf 8 GB ohne Speicherfehler (mit dem int8-Modell war ab 5 ein Fehler). Alle Referenzen kommen vor: Buehne mit Backsteinwand, Kade links, Jessy rechts, Rig mit Keyboard in der Mitte, zweiter Mann hinter dem Pult. Gesichtsmetrik (3 Gesichter, 171 px): Kade 0,65 und Jessy 0,67 ("passt" fuer beide).
- Stärken / Schwächen: Gesichter und Outfits (Tattoos, Zopf, Stulpen, Brille, Blondhaar, Brust-Tattoo) gut uebernommen; Rig deutlich anders als die Vorlage (nur sinngemaess, Laptop und Keyboard erfunden); unsinnige Schrift unten links und Logo-Artefakt unten rechts im Bild. Zweiter Mann ist erwartungsgemaess ein zweiter Kade (gleiche Referenz). Pose/Anordnung folgt dem Prompt nur grob (Personen stehen vorn, nicht auf der Buehne verteilt wie beschrieben).
- Laufzeit / VRAM: 300 s fuer 1 Bild (16:9 hd, 5 Referenzen) auf 8 GB, ohne Speicherfehler. 4 Referenzen mit int8 brauchten 280 s: das kleinere Modell bringt keine Zeitersparnis, nur mehr Referenzen.
- Empfehlung: einsetzen, wenn 5 Referenzen noetig sind (Experten-Modus nicht mehr noetig, `min_vram_gb` 8); fuer weniger Referenzen bleibt int8. Fast-LoRA und 6-8 Referenzen als naechster Schritt pruefen.
- Belege: lokal `Bilder/Data/modelltest/2026-12-01/w4a8_5refs_v01.png` (+ Sidecar), nicht im Repo.

### 2026-11-30 – Krea 2 Turbo + Identity-Edit-LoRA v2 (conradlocke, Nodes comfyui-krea2edit) – Person in Szene einsetzen
- System: CachyOS
- Setup: Workflow `krea2.identity_edit.2` (neu, experimentell): Krea 2 Turbo fp8 scaled, Qwen3-VL-4B fp8 (type krea2), qwen_image_vae, LoRA `krea2_identity_edit_v2` (1,83 GB, SHA-256 mit HF-Repo identisch, Staerke 1,0), Nodes `Krea2EditModelPatch` (ref_boost 4, fit) und `Krea2EditGroundedEncode` (grounding 768), 10 Schritte, CFG 1, euler/simple, 3:4 hd, Seed 4242. Bild 1 = Jessy-Ganzkoerper (Szene), Bild 2 = Kade-Portrait (Person). Prompt: "Replace the woman with this person. Keep her pose, framing and the background." Die Custom-Node-Gruppe `comfyui-krea2edit` (keine zusaetzlichen Python-Pakete) wurde mit Freigabe des Benutzers aus der alten ComfyUI-Installation in die Studio-Installation kopiert.
- Ergebnis: gut – Gesichtsmetrik 0,83 zu Kade ("passt", besser als H3-Swap 0,72), 0,05 zu Jessy; Glatze mit Tribal-Tattoos, Bart mit Zopf, Sonnenbrille, Arm-Tattoos klar Kade.
- Stärken / Schwächen: schaerfste Gesichtstreue bisher bei einem Swap. Schwaechen: es war nur ein Portrait als Person vorhanden, Koerper/Kleidung stammen teils aus der Szene (Cargohose, Doc Martens von Jessy) und teils erfunden (Stulpen mit Ketten an beiden Armen, laut Karte nur rechts); Kleidungstreue braucht ein Ganzkoerper-Referenzbild der Person. Nur eine Quelle getestet, keine echte Szene mit Nebenfiguren.
- Laufzeit / VRAM: 158 s fuer 1 Bild (ca. 1 MP, erster Lauf inkl. Modellladen) auf 8 GB, ohne Speicherfehler.
- Empfehlung: einsetzen fuer Gesichts-/Personentausch mit Portrait-Referenz; naechster Test mit Ganzkoerper-Referenz und echter Szene. Lizenz (LICENSE_V2 im HF-Repo) vor dauerhafter Nutzung pruefen.
- Belege: lokal `Bilder/Data/modelltest/2026-11-30/krea2_idedit_v01.png` (+ Sidecar), nicht im Repo.

### 2026-11-30 – BFS Best Face Swap fuer H3 Image (v0.1, civitai 2027766) – NICHT getestet
- System: CachyOS
- Setup: LoRA (71,5 MB) und Workflow-JSON liegen vor, Workflow geprueft. Benoetigt die Custom-Node-Gruppe BFSNodes (alisson-anjos/ComfyUI-BFSNodes), KJNodes (Set/Get), SAM 3.1 und ein Molmo-Modell sowie ein **interaktives Auswahlfenster** in der ComfyUI-Oberflaeche (Personen per Farb-Reiter markieren); per API/Studio nicht ausloesbar.
- Ergebnis: nicht eingesetzt, Installation und Test zurueckgestellt (siehe Empfehlung).
- Empfehlung: nur auf Wunsch gemeinsam in der ComfyUI-Oberflaeche testen; fuer den Studio-Alltag sind die beiden Swap-Verfahren oben (H3-LoRA 0,72; Krea 2 Identity Edit 0,83) ohne Zusatz-Nodes bzw. mit einer kleinen Node-Gruppe ausreichend.

### 2026-11-30 – H3 Image Character-Swap-LoRA V1 (akatz-ai) – Charakter in eine Quellfigur einsetzen
- System: CachyOS
- Setup: Workflow `h3image.charswap.2` (Kopie von `h3image.multiref.2` mit `LoraLoaderModelOnly`), LoRA `h3_image_character_swap_v1.safetensors` (155,1 MB, SHA-256 geprueft, Staerke 1,0), Basis H3 Image INT8 ConvRot, 6 Schritte, CFG 1, euler/simple, 3:4 (hd), Seed 4242. Bild 1 = Jessy-Ganzkoerper (Quelle), Bild 2 = Kade-Ganzkoerper (Charakter). Prompt: "Replace the woman in <Picture 1> with the character from <Picture 2>. Keep her position, pose and framing. Preserve the background. Carry over the reference character's face, costume and materials, and match the light in the source shot."
- Ergebnis: gut – Kade klar erkennbar (Glatze mit Tribal-Tattoos, geflochtener Bartzopf, Sonnenbrille, Arm-Tattoos, Stulpen, Kette am Arm auf der laut Karte richtigen Seite, Boots). Gesichtsmetrik: 0,719 zu Kade ("passt"), 0,034 zu Jessy (Quelle, "weicht ab"); Gesicht im Ergebnis 178 px.
- Stärken / Schwächen: uebernimmt Gesicht, Kleidung und Material zuverlaessig; Pose/Rahmung der Quelle uebernommen. Schwaeche des Tests: die Quelle ist eine schlichte Studio-Ganzkoerperaufnahme, ob Hintergrund und Nebenfiguren in einer echten Szene erhalten bleiben, ist damit NICHT belegt. Mehrpersonen-Szenen, Pruefung auf Reste des Original-Outfits und Einzelfall nicht getestet. Der Autor hat nur mit INT8 ConvRot getestet (hier identisch).
- Laufzeit / VRAM: 151 s fuer 1 Bild (3:4, ca. 1 MP) auf 8 GB, ohne Speicherfehler.
- Empfehlung: einsetzen, wenn eine vorhandene Figur durch einen Charakter ersetzt werden soll (Charakterbogen als Bild 2); als Naechstes mit echter Szene und Mehrpersonenbild pruefen. Lizenz: MiniMax-H3-Image Community License.
- Belege: lokal `Bilder/Data/modelltest/2026-11-30/charswap_v1_v01.png` (+ Sidecar), nicht im Repo.

### 2026-11-30 – FLUX.2 Klein 9B (flux2_9b.multiref.2) – Gesichts-Korrektur per Ausschnitt und Rueckblenden
- System: CachyOS
- Setup: Studio-Funktion `POST /api/faces/fix`: Gesicht ausschneiden (quadratisch, 2,6x Gesichtsgroesse, auf 640-1024 px skaliert), Klein 9B mit Prompt "Replace the face of the person in image 1 with the face of the person in image 2. Keep everything else unchanged: head angle, expression, lighting, skin tone and hair.", Referenz = bestes passendes Bild der Charakterkarte; Ergebnis farbangeglichen und mit weicher Ellipsenmaske zurueckgesetzt. Testbild: Klein-4B-Szene mit Kade und Jessy (je ein Portrait als Referenz), 16:9, Gesichter 223/198 px
- Ergebnis: gut – Identitaetswechsel Jessy->Kade: Aehnlichkeit zur Referenz 0,12 -> 0,65, Groesse, Licht und Naht unauffaellig; bereits gute Gesichter bleiben praktisch gleich (Jessy->Jessy 0,65 -> 0,63, Kade 0,70 -> 0,67, kleine Einbussen durch Neuzeichnen und Blenden)
- Stärken / Schwächen: wirkt, wenn das Gesicht deutlich abweicht; bei bereits passenden Gesichtern bringt es nichts (Funktion meldet Aehnlichkeit vorher/nachher und warnt, wenn sie sinkt); Brille/Sonnenbrille blieb erhalten
- Laufzeit / VRAM: 36-54 s je Gesicht, 8 GB reichen
- Empfehlung: einsetzen fuer Gesichter mit Aehnlichkeit unter ca. 0,45; Ergebnis immer pruefen, Freigabe nur durch den Benutzer
- Belege: lokal Test-Ergebnisordner (Scratchpad), nicht im Repo

### 2026-11-30 – Qwen-Image-Edit-2511 (qwen.edit.keep_size.2) – Gesichts-Korrektur (nicht geeignet)
- System: CachyOS
- Setup: gleicher Ausschnitt wie oben, Workflow `qwen.edit.keep_size.2` (Ausschnitt als Bild 1, Referenzportrait als Bild 2), zwei Prompt-Fassungen
- Ergebnis: schlecht – (1) Prompt mit "beard, tattoos, glasses": Qwen zeichnete Bart und Brille dazu, eine Frau bekam einen Bart; (2) Prompt ohne diese Woerter: Qwen uebernahm das Framing des Referenzportraits (riesiges Gesicht im Ausschnitt), das eingesetzte Gesicht war unbrauchbar gross und verzerrt; Aehnlichkeit fiel von 0,65 auf 0,57 bzw. 0,45
- Stärken / Schwächen: bestaetigt die Regeln "Ausschnitt folgt der Referenz" und "genannte Merkmale werden hinzugefuegt"
- Laufzeit / VRAM: 60-75 s je Gesicht
- Empfehlung: nicht einsetzen fuer Gesichts-Korrektur per Ausschnitt; im Standardprompt keine Merkmale wie Bart oder Brille nennen
- Belege: lokal Test-Ergebnisordner (Scratchpad), nicht im Repo

### 2026-11-30 – FLUX.2 Klein 9B über die neue Oberfläche – Live-Test Warteschlange, Vorschau, Abbrechen
- System: CachyOS
- Setup: ComfyUI per Klick in der Oberfläche gestartet (`--preview-method auto`), Text-zu-Bild `flux2_9b.text_to_image`, 16:9 1280x720, 3 Aufträge (Küche, Dach+Proberaum-Text), Warteschlange mit 1 wartendem Auftrag, ein Auftrag abgebrochen, ComfyUI per Klick beendet
- Ergebnis: gut – Fortschritt (Schritt x von 4, Restzeit) und wachsendes Vorschaubild live sichtbar, Warteschlange nimmt Aufträge an und reiht sie ab, Abbrechen wird als „abgebrochen“ im Verlauf geführt, Start/Stop und Konsole funktionieren (auch nach Neustart der Oberfläche über die PID-Datei)
- Stärken / Schwächen: Laufzeit 23-30 s je Bild; sehr schnell hintereinander angeklickte „In Warteschlange legen“-Klicks wurden verschluckt (Oberfläche sperrt kurz); beim Abbrechen kurz vor Schluss war das Bild schon gespeichert
- Laufzeit / VRAM: 8 GB reichen, ComfyUI-Warnung zu CUDA 12.8 in der Konsole orange hervorgehoben
- Empfehlung: UI-Pfad fuer Text-zu-Bild mit Klein 9B freigegeben; Mehrfachreferenzen und H3 ueber die Oberflaeche noch nicht getestet
- Belege: lokal im Test-Ergebnisordner (Scratchpad), nicht im Repo

### 2026-11-30 – Opus-MT de-en (ONNX, quantisiert) – Szenenbeschreibung uebersetzen
- System: CachyOS
- Setup: lokal `models/opus_mt_de_en/`, ONNX Runtime auf der CPU, ueber die Studio-Oberflaeche; 1 Satz: "Eine Frau steht auf einer Dachterrasse und hält eine Gitarre, cinematic, Nahaufnahme."
- Ergebnis: gut in diesem einen Fall – "A woman stands on a rooftop terrace holding a guitar, cinematic, close-up."
- Stärken / Schwächen: Satz und Stichwoerter korrekt uebersetzt. Nur ein Satz getestet, keine Aussage ueber laengere Texte, Fachbegriffe oder mehrere Personen
- Laufzeit / VRAM: nicht gemessen; laeuft auf der CPU
- Empfehlung: einsetzen fuer Vorschlaege, die der Benutzer prueft; vor einer weiteren Bewertung mehr Saetze testen
- Belege: Ein- und Ausgabe oben

### 2026-11-30 – InsightFace buffalo_l – zwei Gesichter einzeln mit Charakterkarten vergleichen
- System: CachyOS
- Setup: H3-Ergebnis `scene_v04` (1536x864, 2 Personen) als Kopie, `/api/faces/detect` und `/api/faces/compare`; Karten mit 4 (Jessy) und 5 Bildern (Kade, Karte nur in der Testkopie). Es zaehlt der beste Wert je Gesicht
- Ergebnis: gut in diesem einen Bild – beide Gesichter gefunden (257 und 300 px): Jessy 0,58, Kade 0,65, beide "passt"
- Stärken / Schwächen: Zuordnung je Person statt nur fuer das groesste Gesicht. Der beste Wert faellt hoeher aus als ein Mittelwert und ist nicht direkt mit der bisherigen Gesichtsmetrik vergleichbar. Vertauschte Zuordnungen und kleine Gesichter nicht getestet
- Laufzeit / VRAM: nicht gemessen; laeuft auf der CPU
- Empfehlung: einsetzen als Hinweis fuer Szenen mit mehreren Personen, nicht fuer eine automatische Freigabe
- Belege: Originalbild lokal im Projekt `test` (nicht im Repo), Testkopie nicht aufbewahrt

### 2026-11-30 – PyTorch 2.11 cu130 statt cu128 (ComfyUI-Umgebung) – Geschwindigkeitsvergleich
- System: CachyOS (RTX 3060 Ti 8 GB, Treiber 620.73)
- Setup: Kopie der ComfyUI-venv (`venv-cu130`, torch 2.11.0+cu130, torchvision/audio cu130) gegen die Original-venv (2.11.0+cu128); ComfyUI 0.46.0 `--preview-method auto`, je Umgebung allein gestartet; gleiche Aufgaben und Seeds ueber `python -m no0bz_production_studio.cli generate`: Klein 9B Text-zu-Bild 16:9 (Seed 1, 2) und Qwen 1 Referenz 16:9 (Seed 1, 2); Zeiten aus `duration_s` im Sidecar
- Ergebnis: brauchbar – minimal schneller, kein Qualitaetsunterschied geprueft: 9B 28/26 s (cu130) gegen 30/28 s (cu128); Qwen 46/44 s gegen 58/46 s (erster Lauf mit Modellladen). Die orangefarbene ComfyUI-Warnung "PyTorch CUDA version below 13.0" erscheint nur mit cu128
- Stärken / Schwächen: Gewinn etwa 5-8 % bzw. nur beim ersten Lauf; ein erster Messlauf war ungueltig (zweite ComfyUI hielt noch VRAM) und wurde wiederholt. GGUF-Nodes liefen unveraendert. Nur 2 Seeds je Fall, also grobe Messung
- Laufzeit / VRAM: siehe oben; Kopie belegt ca. 8,6 GB Platte
- Empfehlung: Umstieg optional (kleiner Gewinn, Warnung verschwindet); Produktiv-venv bleibt vorerst unveraendert, Umschalten nur nach Freigabe des Benutzers
- Belege: lokal `~/no0bz-reference-studio-comfyui/venv-cu130`, Rohdaten im Scratchpad (nicht im Repo)

### 2026-11-30 – CLIP ViT-B/32 (ONNX, quantisiert) + InsightFace – Kategorie und Gruppe vorschlagen
- System: CachyOS
- Setup: `Xenova/clip-vit-base-patch32` (lokal `models/clip_onnx/`, ONNX Runtime auf der CPU) mit den 27 festen Begriffen aus `classify.py`, dazu Gesichtserkennung mit InsightFace `buffalo_l`; ueber die Studio-Oberflaeche mit Kopien von 33 Referenzbildern und 1 Ergebnisbild, alle zusammen in Paketen zu 8 Bildern
- Ergebnis: gut fuer Kategorien, als Vorschlag brauchbar fuer Gruppen – bei allen 34 Bildern war die erste Kategorie richtig; ein Fernseher im Ordner `orte` wurde als Requisit erkannt
- Stärken / Schwächen: Alle 14 Requisitenbilder richtig benannt (Instrumente 74–100 %, Fernseher 99 %). Beide Clubbuehnen als "Probenraum" (67–68 %) erkannt, also Gruppe "Innenraum" statt "Buehne". 6 von 11 Charakterbildern als "Figur / Illustration" (37–73 %) eingeordnet, die Kategorie Charakter stimmte trotzdem. Bei 3 Bildern kam der erste Vorschlag "Charakter" aus der Gesichtserkennung. Kleine, einseitige Stichprobe; die Prozentwerte sind keine Trefferquote
- Laufzeit / VRAM: nicht gemessen; CLIP und InsightFace laufen auf der CPU
- Empfehlung: einsetzen fuer Vorschlaege, die der Benutzer prueft; nicht einsetzen fuer automatisches Verschieben oder Gruppieren
- Belege: Test mit temporaeren Kopien, keine Bilder aufbewahrt

### 2026-11-30 – FLUX.2 Klein 9B (GGUF Q8_0 + RealSkin/HighDetail) – Text-zu-Bild: Orte und Requisiten fuer die Referenzbibliothek
- System: CachyOS
- Setup: `flux2_9b.text_to_image` ueber die Studio-Oberflaeche (`/api/generate`), 16:9 (1280x720), Seed 7; 4 leere Orte (Probenraum, Clubbuehne, Kueche, Dachterrasse; mit `--realism`-Text) und 4 Requisiten (Bass, Mikrofon, CRT-Fernseher, Akustikgitarre; neutraler grauer Hintergrund, ohne Realismus-Text); ComfyUI `--lowvram`
- Ergebnis: gut fuer Requisiten und Orte; Einzelbilder mit Fehlern: Clubbuehne zeigt am Bildrand einen Menschen trotz "No people", Dachterrasse und Clubbuehne tragen eine Smartphone-Kamera-Oberflaeche (Realismus-Text "smartphone snapshot" erzeugt Handy-Overlay)
- Stärken / Schwächen: Orte glaubwuerdig, mehr Details als 4B (Kuechenmoebel, Dachrand); Requisiten sauber, Mikrofon-Staender plausibel; "No people" wird nicht verlaesslich befolgt
- Laufzeit / VRAM: 24-34 s je Bild, 8 GB reichen
- Empfehlung: einsetzen fuer Orts- und Requisiten-Referenzen; fuer Orte statt "smartphone snapshot" einen Text ohne Handy-Bezug testen und Personen-Bilder vor Nutzung pruefen
- Belege: lokal `Bilder/orte/flux2_klein_9b/`, `Bilder/requsiten/flux2_klein_9b/` (nicht im Repo)

### 2026-11-30 – FLUX.2 Klein 4B – Text-zu-Bild: Orte und Requisiten fuer die Referenzbibliothek
- System: CachyOS
- Setup: `flux2.text_to_image` ueber die Studio-Oberflaeche, gleiche 8 Prompts, 16:9, Seed 7 wie beim 9B-Eintrag
- Ergebnis: brauchbar bis gut – Requisiten sauber, Orte etwas leerer/einfacher; Clubbuehne mit Person am linken Rand, Smartphone-Overlay auf Probenraum
- Stärken / Schwächen: sehr schnell; weniger Detail als 9B; gleiche "No people"-Schwaeche
- Laufzeit / VRAM: 6 s je Bild (erstes 16 s mit Modellladen)
- Empfehlung: einsetzen fuer schnelle Orts-/Requisiten-Entwuerfe; fuer die Bibliothek eher 9B
- Belege: lokal `Bilder/orte/flux2_klein_4b/`, `Bilder/requsiten/flux2_klein_4b/` (nicht im Repo)

### 2026-11-30 – Qwen-Image-Edit-2511 (Studio-Oberflaeche) – Integrationstest Erzeugen ueber die UI
- System: CachyOS
- Setup: Oberflaeche -> `POST /api/generate`, Workflow `qwen.multiref.1` (Q5_K_M GGUF + Lightning 4 Steps), 1 Referenz (Kade-Puppe, Rolle character, Kade-Modus), 9:16 (720x1280), Seed 11, ComfyUI mit `--lowvram`
- Ergebnis: gut – Referenz-Figur (Logo BURNCIRCUIT, Tattoos, Stirnband) erhalten, Buehne wie im Prompt, Ganzkoerper; Sidecar-JSON mit Status `unreviewed`; kein Modellvergleich, Funktionstest der UI
- Stärken / Schwächen: Auftrag, Fortschritt, Ergebnisablage und Galerie-Eintrag funktionieren; zweiter Auftrag ohne Referenz wurde mit Klartext-Fehler abgelehnt
- Laufzeit / VRAM: 70 s inkl. Modellladen, 8 GB reichen
- Empfehlung: UI-Pfad fuer Qwen mit 1 Referenz freigegeben
- Belege: lokal `ui-test/2026-11-30/ui_qwen_kade_v01.png` (Scratchpad-Datenordner, nicht im Repo)

### 2026-11-29 – MiniMax H3 Image (INT8 ConvRot) – Gruppenbild Puppen, 4 Referenzen + Text
- System: CachyOS
- Setup: `workflows/h3/h3_image_multiref_4.json` (Studio-Engine `h3image`), 4 kostümierte Puppenbilder als `<Picture 1..4>` mit je 0,3 MP, fünfte Figur (Moxxaro) nur im Text, 1344x768, Seed 4, 6 Schritte, CFG 1; `--lowvram`-Neustart von ComfyUI vorausgegangen
- Ergebnis: gut – fünf Puppen in einem Bild; die vier mit Referenz originalgetreu (Outfits, Logos RUST ANGELS/BURNCIRCUIT/STATIC 07, pinkes Shirt mit Karorock), die fünfte plausibel aus dem Text
- Stärken / Schwächen: Gruppe mit mehreren Referenzen sehr stark; Moxxaro ohne Referenz weicht von seiner Vorlage ab (Outfit erfunden)
- Laufzeit / VRAM: 280 s; 8 GB reichen für 4 Referenzen
- Empfehlung: einsetzen für Gruppenbilder bis 4 Referenzen; Figur 5 nur per Text oder per Inpainting nachträglich
- Belege: `reports/system_audit.md` (Abschnitt MiniMax H3 Image), lokal `scratchpad`-Ausgabe `h3image_4_00001_.png`

### 2026-11-29 – MiniMax H3 Image – 5 Referenzen (Puppen) auf 8 GB
- System: CachyOS
- Setup: `h3_image_multiref` mit 5 Referenzen (Bögen 0,5 MP, dann Einzelpuppen 0,3 und 0,15 MP), 1344x768, auch nach Neustart mit `--lowvram`
- Ergebnis: schlecht – Speicherfehler (OOM) im Node `MiniMaxH3ImageConditioning` (Text-Encoder 32B), unabhängig von der Referenzgröße
- Stärken / Schwächen: harte Grenze der 8-GB-Karte bei 5 Referenzen (3–4 gehen)
- Laufzeit / VRAM: Abbruch nach ca. 20 s, VRAM erschöpft
- Empfehlung: nicht einsetzen für 5+ Referenzen auf 8 GB; mit RTX 5070 Ti (16 GB) ungetestet
- Belege: `reports/system_audit.md`

### 2026-11-29 – MiniMax H3 Image – Outfit-Tausch (Quelle + Outfit-Referenz)
- System: CachyOS
- Setup: `h3_image_multiref_2.json`, `<Picture 1>` Quellbild (Kade am Betonwand), `<Picture 2>` BURNCIRCUIT-Kostümbild, 768x1344, Seed 2, 6 Schritte
- Ergebnis: gut – kurze Ärmel, Logo, Stulpen/Hose/Wand bleiben; Gesichtsähnlichkeit zur Quelle 0,77 (Klein 9B: 0,93)
- Stärken / Schwächen: natürlicher Sitz; Gesicht verändert sich etwas stärker als bei 9B
- Laufzeit / VRAM: 186 s
- Empfehlung: einsetzen, wenn Qualität vor Tempo geht; sonst 9B-Edit
- Belege: `reports/system_audit.md`

### 2026-11-29 – MiniMax H3 Image – Person + Objekt + Ort (3 Referenzen)
- System: CachyOS
- Setup: `h3_image_multiref_3.json` (0,8 MP je Referenz), Kade-Portrait, `BASS_kade`, Dach-Location, 1344x768, Seed 1, Realismus-Prompt, „nur eine Person“
- Ergebnis: gut – nur Kade im Bild, Backsteinmauer und Skyline im Dunst, 5-Saiter matt/abgeschabt; Gesichtsähnlichkeit 0,58–0,60 zum freigegebenen Kade (wie 9B)
- Stärken / Schwächen: beste Ortstreue aller Tests ohne Fremdpersonen; langsam
- Laufzeit / VRAM: 227 s
- Empfehlung: einsetzen für Szenen mit Ort + Figur + Objekt
- Belege: `reports/system_audit.md`

### 2026-11-29 – MiniMax H3 Image – Modellbeschaffung und Eigenschaften
- System: CachyOS
- Setup: `Comfy-Org/MiniMax-H3-Image`: `minimax_h3_image_pruned_int8_convrot.safetensors` (19,5 GiB) + `minimax_h3_image_vae_fp16` (1,1 GiB); Text-Encoder `qwen3vl_32b_minimax_h3_int8_convrot` aus der alten Installation per `extra_model_paths`; `comfy-kitchen` in der venv
- Ergebnis: gut – läuft nativ in ComfyUI 0.46 (Nodes `MiniMaxH3ImageConditioning`, Autogrow-Referenzen `images.image_N`, Prompt-Verweise `<Picture n>`), 6 Schritte, kein CFG
- Stärken / Schwächen: Größen müssen durch 32 teilbar sein (Studio erzwingt `hd`); Lizenz = MiniMax H3 Community License (Gebietseinschränkungen laut Berichten, prüfen)
- Laufzeit / VRAM: Download ca. 20 Minuten pro 10 GB
- Empfehlung: einsetzen mit Lizenzprüfung
- Belege: `workflows/manifest.json` (`h3image.*`), `reports/system_audit.md`

### 2026-11-29 – Klein 9B – Band-Version der restlichen Sets und Requisiten (Video 07)
- System: CachyOS
- Setup: `flux2_9b.text_to_image` / `flux2_9b.multiref.1–2`, 24 Prompts aus `REFERENZBILD-PROMPTS.md`, Kette Set → Auto, hd/Standard, Seeds 112–145
- Ergebnis: gut – 23 von 24 Bildern; Serie konsistent (LOC-A vier Wände, LOC-B drei Ansichten, Auto in allen Ansichten auch unter der Plane); Requisiten gelungen (Skateboard mit TAPE-CAT-Kassette, Booklet „Signal Lost“). 3.4 (CD-R, Format 1:1) scheiterte erst am fehlenden Format, danach Text in Zeile 2 fehlerhaft („KIIILED THE MP3“, „iPHONE“ fehlt)
- Stärken / Schwächen: Kette Set → Auto → Innenraum hält Details; Schrift auf Handschrift-Requisiten unzuverlässig
- Laufzeit / VRAM: 30–60 s je Bild
- Empfehlung: einsetzen für Sets/Requisiten; Schrift prüfen und ggf. per Inpainting korrigieren
- Belege: `reports/system_audit.md`; lokal `studio_data/video07-refs/`

### 2026-11-29 – Puppen-Version der Referenzbild-Planung (Qwen Kostüme, Klein 9B Sets)
- System: CachyOS
- Setup: `scripts/make_puppet_plan.py` aus `REFERENZBILD-PROMPTS.md`; 5 Kostümfiguren mit Qwen (1 Charakterbogen, 9:16), 2 Mund-offen-Bilder (Qwen, Bogen + Ganzkörper), Sets LOC-A/LOC-B/Auto und 2 Requisiten mit 9B (Miniatur-Stilschwanz); Zuordnung Jessy→Rasta-Sängerin, Kade→Bassist, Rei→Gitarrist, Aleksi→Moxxaro, Marcus→Schlagzeugerin
- Ergebnis: gut – alle Logos stimmen (RUST ANGELS, BURNCIRCUIT, TAPE CAT, LOWBIT RECORDS, STATIC 07), Zubehör korrekt; Miniatur-Sets konsistent. Mangel: bei Rei Reste der Bogen-Beschriftung am Bildrand; Requisiten wirken wie echte Makrofotos
- Stärken / Schwächen: Qwen setzt Schrift auf Puppen besser um als auf Menschen; „puppet-sized“ allein reicht für Requisiten nicht
- Laufzeit / VRAM: 40–70 s je Bild
- Empfehlung: einsetzen; Requisiten mit „tiny scale, macro photo of a miniature“ betonen
- Belege: `reports/system_audit.md`, `docs/PROMPT_LEITFADEN.md`; lokal `studio_data/video07-puppen/`

### 2026-11-29 – Klein 9B / Klein 4B – Referenzbilder aus der Video-07-Planung (Sets, Auto, Requisiten, Jessy)
- System: CachyOS
- Setup: 9 Prompts, `flux2_9b.text_to_image`/`multiref.1–4`, Parkplatz LOC-B mit 4B und 9B, Auto außen (Ref LOC-B), Auto innen (Ref Auto außen), Megafon, Red Cups (4:3), Flock-Kamera, Jessy Kostüm draußen (3 Refs) und Mund offen (4 Refs, 3:4)
- Ergebnis: gut – Auto mattschwarz mit roter Beifahrertür im richtigen Parkplatz, Innenraum mit Duftbaum/Kassettenradio; Jessy Gesichtsähnlichkeit 0,84 (draußen) und 0,62 (Mund offen). 9B sauberer als 4B bei LOC-B
- Stärken / Schwächen: Gemini-Prompts lassen sich mit Präfix „Image N shows …“ fast unverändert nutzen; Jessy Mund-offen kam als Ganzkörper statt Portrait
- Laufzeit / VRAM: 18–64 s
- Empfehlung: einsetzen für Sets/Requisiten/Kostüme; 9B statt 4B für Sets
- Belege: `reports/system_audit.md`; lokal `studio_data/video07-refs/`

### 2026-11-29 – Flux.1 Kontext Dev (fp8) – Outfit-Tausch per gestitchtem Bild
- System: CachyOS
- Setup: `flux1-dev-kontext_fp8_scaled` + clip_l + t5xxl_fp16 + ae, ImageStitch (Quelle links, Outfit rechts), FluxGuidance 2.5, 20 Schritte, Seed 4
- Ergebnis: brauchbar – ändert nur das Shirt (Gesicht, Stulpen, Hose bleiben), behält aber den ärmellosen Schnitt; Ausgabe ist das gestitchte Doppelbild
- Stärken / Schwächen: gute Erhaltung des Rests; Schnittform wird nicht übernommen
- Laufzeit / VRAM: 110 s
- Empfehlung: nicht einsetzen für Outfit-Tausch (9B-Edit besser)
- Belege: `reports/system_audit.md`

### 2026-11-29 – OmniGen2 (fp16) – 2 Referenzen (Kade + Bass)
- System: CachyOS
- Setup: `omnigen2_fp16` + `qwen_2.5_vl_fp16` (Typ omnigen2) + ae, ReferenceLatent ×2, DualCFGGuider 5/2, 20 Schritte, 1280x720, Seed 3
- Ergebnis: schlecht für Identität – Sonnenbrille/Bart/Kopf-Tattoo grob erkannt, Zopf fehlt, schwächer als Qwen und 9B
- Stärken / Schwächen: läuft stabil; Identitätstreue gering
- Laufzeit / VRAM: 172 s
- Empfehlung: nicht einsetzen
- Belege: `reports/system_audit.md`

### 2026-11-29 – Krea 2 Turbo (INT8 ConvRot) – Text-zu-Bild
- System: CachyOS
- Setup: `krea2_turbo_int8_convrot` + `qwen3vl_4b_fp8_scaled` (Typ krea2) + `qwen_image_vae`, 8 Schritte, CFG 1, 1536x864 / 1280x720
- Ergebnis: brauchbar – sehr fotografisch (LOC-B stimmungsvoll, aber freier als 9B); ohne Referenzen keine Figurtreue (erfundenes Gesichts-Tattoo, Selfie-Ausschnitt)
- Stärken / Schwächen: schnell, Foto-Look; keine Referenzfunktion in diesem Workflow
- Laufzeit / VRAM: 84 s (Orts-Prompt), 51 s (Schnappschuss)
- Empfehlung: evtl. für Orte/Stimmungen ohne Personen; nicht für Figuren
- Belege: `reports/system_audit.md`

### 2026-11-29 – Qwen-Image-Edit-2511 – Outfit-Tausch: Qwen-Komplett-Edit, Segment-Swap (eng), 9B-Edit im Vergleich
- System: CachyOS
- Setup: Quelle = 9B-Realismusbild von Kade, Outfit-Referenz BURNCIRCUIT-Kostüm; V1 Segment-Swap Grow 3/Blur 3, V2 wie V1 minus „face and beard“-Maske (`SAM3`), V3 Klein-9B-Edit (`flux2_9b.multiref.2`), V4 `qwen.edit.keep_size.2`; Seed 71
- Ergebnis: V3 gut (Änderung außerhalb Shirt 18, Gesicht 0,93); V1/V2 brauchbar (Rest pixelgleich 0,0, Gesicht 0,99, aber ärmelloser kastenförmiger Schnitt, harte Kanten); V4 schlecht (übernimmt Shorts/Socken/Sonnenbrille, Gesicht 0,46)
- Stärken / Schwächen: Maskenmethode erhält Pixel, aber nicht die Schnittform; Qwen-Komplett-Edit überträgt das ganze Outfit
- Laufzeit / VRAM: 57–110 s
- Empfehlung: einsetzen 9B-Edit für Kleidung; Segment-Swap für Objekte; nicht Qwen-Komplett-Edit
- Belege: `reports/system_audit.md` (Abschnitt Outfit-Tausch)

### 2026-11-29 – Qwen – Lichtreferenz (Rolle `lighting`)
- System: CachyOS
- Setup: `qwen.multiref.2`, Kade-Portrait + `LOC_haze` (orangefarbener Dunst, Leuchtröhren) als Lichtreferenz, 16:9, Seed 81
- Ergebnis: gut – Lichtstimmung übernommen, Kade scharf und erkennbar
- Stärken / Schwächen: Lichtreferenz funktioniert über die Rolle im Prompt
- Laufzeit / VRAM: 52 s
- Empfehlung: einsetzen
- Belege: `reports/system_audit.md`

### 2026-11-29 – Qwen – Kade als Holzpuppe im Stil der Reggae-Puppen
- System: CachyOS
- Setup: `qwen.multiref.2`, Kade-Portrait + Bassist-Bogen als Stilreferenz, 9:16, Seed 61
- Ergebnis: brauchbar – Merkmale bleiben (Kopf-Tattoo, Zopfbart, Sonnenbrille, Arm-Tattoos, Shirt), wirkt aber eher wie glänzende Vinyl-Figur als Holz-Marionette
- Stärken / Schwächen: Identitätsmerkmale gut, Material nicht ganz getroffen
- Laufzeit / VRAM: 52 s
- Empfehlung: einsetzen mit Prompt-Nachschärfung („wooden“ betonen)
- Belege: `reports/system_audit.md`

### 2026-11-29 – Qwen – „full body“ mit Ganzkörper-Referenz zuerst (3 Seeds)
- System: CachyOS
- Setup: `qwen.multiref.2`, Reihenfolge Ganzkörper-Bild, dann Portrait, 9:16, Seeds 300–302
- Ergebnis: gut – Ganzkörper wird geliefert; mit Portrait zuerst kam ein Halbkörper-Ausschnitt
- Stärken / Schwächen: Qwen übernimmt das Framing der ersten Referenz
- Laufzeit / VRAM: 141 s für 3 Bilder
- Empfehlung: einsetzen; Ganzkörper-Referenz zuerst
- Belege: `docs/PROMPT_LEITFADEN.md`

### 2026-11-29 – Qwen Multiple-Angles-LoRA (fal) – Kamera-Einstellungsgrößen (close-up / wide shot)
- System: CachyOS
- Setup: `qwen.camera_angle` (`workflows/qwen/camera_angle_lora.json`), `<sks> front view eye-level shot close-up` bzw. `wide shot`, Referenz = Puppen-Szene, Seeds 51/52
- Ergebnis: gut – Close-up zoomt deutlich, Wide zeigt die ganze Bühne samt Zuschauerreihen; Szene bleibt konstant
- Stärken / Schwächen: löst die Einstellungsgrößen-Frage, die der Prompt allein nicht löst
- Laufzeit / VRAM: 51–55 s
- Empfehlung: einsetzen für Einstellungsgrößen und Winkel
- Belege: `reports/system_audit.md`, `docs/PROMPT_LEITFADEN.md`

### 2026-11-29 – Qwen – Mund offen (Lipsync-Referenz, Kade)
- System: CachyOS
- Setup: `qwen.multiref.1`, freigegebenes Kade-Portrait, „Keep everything identical … only change his expression: mouth wide open growling“, 9:16, Seed 31
- Ergebnis: gut – lautes Growl mit Zähnen, Rest identisch
- Stärken / Schwächen: brauchbar als Mund-Referenz
- Laufzeit / VRAM: 44 s
- Empfehlung: einsetzen
- Belege: `reports/system_audit.md`

### 2026-11-29 – Qwen – Szene schrittweise aufbauen und Kontinuität (Puppen)
- System: CachyOS
- Setup: `qwen.edit.keep_size.2` (Szene als Bild 1, Charakterbogen als Bild 2) für Trompeterin, dann Schlagzeugerin; Kontinuität mit `qwen.multiref.3` (zwei Bögen + Szene), Seeds 21/22/41/42
- Ergebnis: brauchbar – Figur wird sauber eingefügt (Bühne/Licht/Puppen unverändert), Schlagzeugerin nur halb sichtbar (Position ungenau); Bühne über Halbtotale/Nahaufnahme konstant, aber die Nahaufnahme wurde nicht umgesetzt (gleiche Einstellung, anderes Licht)
- Stärken / Schwächen: Position im Prompt genau beschreiben; Einstellungsgröße über Prompt kaum steuerbar
- Laufzeit / VRAM: 59–67 s
- Empfehlung: einsetzen zum Einfügen; Einstellungsgröße über Kamera-LoRA
- Belege: `reports/system_audit.md`; lokal `studio_data/puppets-build/`

### 2026-11-29 – Qwen vs. Klein 4B vs. Klein 9B – Engine-Vergleich Identität mit Gesichtsmetrik (Kade)
- System: CachyOS
- Setup: je 3 Seeds (200–202), gleicher Prompt, Refs Portrait + Ganzkörper, 9:16, Metrik gegen freigegebene Bilder
- Ergebnis: brauchbar – Qwen 0,89, 9B 0,70, 4B 0,66; **nicht direkt vergleichbar**: Qwen lieferte Halbkörper mit großem Gesicht (260 px) statt Ganzkörper (130–160 px), kleine Gesichter senken die Metrik
- Stärken / Schwächen: Metrik nur bei gleicher Gesichtsgröße vergleichen
- Laufzeit / VRAM: Qwen ca. 47 s, 4B 17 s, 9B 44 s je Bild
- Empfehlung: Vergleiche bei gleichem Framing wiederholen
- Belege: `reports/system_audit.md`, `reports/qc_face_calibration.json`

### 2026-11-29 – Puppen: Gruppen (Qwen Trio, Klein 9B Quartett), Fadenpuppe, Strand, Nahaufnahme, Refinement
- System: CachyOS
- Setup: Trio Qwen 3 Refs (Gitarrist/Trompeter/Schlagzeugerin), Quartett `flux2_9b.multiref.4`, Moxxaro an Marionettenfäden, Moxxaro + Rasta am Strand (9:16), Rasta-Nahaufnahme singend (9:16), `flux2.refine` auf Puppen-Duo
- Ergebnis: gut für Einzelfiguren/Duo/Fäden/Strand/Nahaufnahme/Refinement; schlecht für Qwen-Trio (Figuren vermischt, 4 statt 3 Puppen); Quartett 9B brauchbar (4 unterscheidbare Figuren, Schlagzeugerin hält Trompete + Stock)
- Stärken / Schwächen: Qwen vermischt Merkmale ab 3 Referenzen; Fäden/Spielleiste per Prompt möglich; Refinement erhält den Puppenstil
- Laufzeit / VRAM: 46–77 s
- Empfehlung: Gruppen ab 3 Figuren mit 9B/H3 oder einzeln erzeugen und zusammensetzen
- Belege: `reports/system_audit.md`; lokal `studio_data/puppets/`

### 2026-11-29 – Qwen / Klein 9B – Puppen-Duo mit expliziter Zuordnung (wer hält was)
- System: CachyOS
- Setup: 2 Charakterbögen (Bassist, Sängerin), Prompt mit „hat KEIN Mikrofon / hat KEIN Instrument“, 16:9; vorher Prompt ohne klare Zuordnung
- Ergebnis: gut – Qwen perfekt, 9B korrekt, aber filmischer und mit echten Menschen als Publikum; ohne Zuordnung: Qwen vertauschte Mikro/Bass, 9B gab beiden einen Bass
- Stärken / Schwächen: Handlung explizit zuordnen und Gegenteil ausschließen
- Laufzeit / VRAM: 40–55 s
- Empfehlung: einsetzen Qwen für stilisierte Figuren
- Belege: `docs/PROMPT_LEITFADEN.md`; lokal `studio_data/puppets/02_Duo/`

### 2026-11-29 – Qwen – Puppen-Charakterbögen (Frontausschnitt, ganzer Bogen, Rückansicht)
- System: CachyOS
- Setup: `qwen.multiref.1`, Bassist-Frontausschnitt (Grün durch Grau ersetzt) bzw. ganzer Bogen bzw. Sängerin-Bogen für Rückansicht, 16:9, Seeds 5/6
- Ergebnis: gut – Stil, Gesicht, Hemd, Schuhe, Kette erhalten; ganzer Bogen funktioniert ohne Ausschneiden; Rückansicht stimmt mit den Bogen-Ansichten (Dreadlocks mit Perlen, Hose, Stiefel)
- Stärken / Schwächen: Bogen liefert die Rückansichten gleich mit; Ausschnitte dürfen keine Nachbarbilder enthalten
- Laufzeit / VRAM: 40–67 s
- Empfehlung: einsetzen
- Belege: `reports/system_audit.md`, `docs/PROMPT_LEITFADEN.md`

### 2026-11-29 – Ref1/Ref2 (reale Fotos) bei Kade – 2 vs. 4 Referenzen, 4 Seeds
- System: CachyOS
- Setup: `flux2_9b.multiref.2` (Portrait + Ganzkörper) gegen `multiref.4` (+ Ref1 + Ref2), 9:16, Seeds 100–103, Metrik
- Ergebnis: brauchbar (Aussage) – Ref1/Ref2 ziehen das Gesicht zu den realen Fotos (+0,08/+0,06), entfernen es vom freigegebenen KI-Kade (0,68 → 0,60) und machen die Ergebnisse unruhiger; Ref1 überträgt Licht/Hintergrund
- Stärken / Schwächen: Entscheidung des Benutzers: Ref1/Ref2 bei Kade weglassen
- Laufzeit / VRAM: 41–64 s je Bild
- Empfehlung: nicht einsetzen für Konsistenz mit den freigegebenen Bildern
- Belege: `docs/QC_FACE.md`

### 2026-11-29 – InsightFace buffalo_l (ArcFace) – Gesichtsmetrik, Kalibrierung
- System: CachyOS
- Setup: `src/no0bz_studio/qc/face.py`, CPU, Kosinus-Ähnlichkeit; alle bisherigen Testbilder gegen freigegebene Referenzen; Schwellen ≥ 0,50 passt / 0,35–0,50 unsicher / < 0,35 weicht ab; Warnung unter 110 px Gesichtsgröße
- Ergebnis: gut – gleiche Figur 0,89, andere Personen −0,01…0,14, Bilder, die klar nach Kade aussehen, 0,5–0,88
- Stärken / Schwächen: Sonnenbrille und kleine Gesichter drücken die Werte; für Puppen nicht kalibriert
- Laufzeit / VRAM: Sekunden je Bild, kein GPU-Bedarf
- Empfehlung: einsetzen als Hinweis (nicht als automatische Freigabe)
- Belege: `docs/QC_FACE.md`, `reports/qc_face_calibration.json`

### 2026-11-29 – Klein 9B – Kostüm-Referenz (BURNCIRCUIT-Shirt), Trio, Proberaum, Konzertfoto
- System: CachyOS
- Setup: `flux2_9b.multiref.1–3`, Kade-Kostüm 4.2.1 (Originalprompt, 9:16 hd, Portrait + Ganzkörper), Trio Kade/Jessy/Rei (16:9), Kade + Jessy im leeren 9B-Proberaum, Konzert-Handyfoto (3 Seeds)
- Ergebnis: gut – Kostüm kurzärmelig, keine Stulpen (wie verlangt), Logo fast korrekt (Zopf verdeckt einen Buchstaben; Qwen: ärmellos, Stulpen, falsche Schrift); Trio drei klare Identitäten; Konzertfoto sehr authentisch, Kade klein; leerer Proberaum ohne Fremdpersonen
- Stärken / Schwächen: bessere Anweisungstreue bei Kleidung und Schrift als Qwen
- Laufzeit / VRAM: 44–85 s
- Empfehlung: einsetzen für Kostüme/Ensemble
- Belege: `reports/system_audit.md`

### 2026-11-29 – Klein 9B – 2/3 Referenzen, Jessy, Kade + Jessy, Realismus-Pass
- System: CachyOS
- Setup: `flux2_9b.multiref.1–3`, Realismus-Prompt, 16:9/9:16, Seeds 61–66
- Ergebnis: gut für Jessy allein (Gesicht, Wellen, Hals-/Brust-Tattoo, Doc Martens), Kade + Jessy, Realismus-Pass (Qwen-Bild mit Filter → „same pose and composition, flat overcast daylight“: Filter weg, Komposition/Bass identisch); schlecht bei Kade + Bass (Bass doppelt, zwei Hälse); brauchbar bei 3 Refs mit Ort (Ort treu, aber Drummer + Akustikgitarre aus der Ortsreferenz dazu)
- Stärken / Schwächen: Objektreferenzen können Instrumente verdoppeln; Ortsreferenzen mit Menschen übertragen die Menschen
- Laufzeit / VRAM: 33–54 s
- Empfehlung: einsetzen für Personen/Paare; Objekte mit Qwen/Segment-Swap; Ortsreferenzen leer halten
- Belege: `reports/system_audit.md`, `docs/PROMPT_LEITFADEN.md`

### 2026-11-29 – Klein-9B-LoRAs (RealSkin, HighDetail, REAL_HDR, Lillify, InstaPic V3, UltraReal V5 Pro) – Realismus
- System: CachyOS
- Setup: `flux2_9b.multiref.1`-Varianten, Stärke RealSkin 1,0 / HighDetail 1,0 / beide 0,7 / REAL_HDR −0,7 / Lillify 1,0 / InstaPic 1,0 mit Trigger „instapic“; UltraReal V5 Pro (Trigger „Make this photo high-quality …“) als Veredler auf Qwen-Bildern; Seed 77, 1280x720
- Ergebnis: brauchbar – Unterschiede subtil: RealSkin+HighDetail (je 0,7) die meiste natürliche Hauttextur, REAL_HDR negativ minimal knackiger, Lillify/InstaPic ähnlich zur Basis; UltraReal V5 Pro schärft Details, **entfernt den Filter/Farbstich nicht**
- Stärken / Schwächen: 9B ohne LoRA leistet den Hauptteil; LoRAs nur Feinschliff
- Laufzeit / VRAM: 22–28 s
- Empfehlung: RealSkin+HighDetail (0,7) als Standard in `flux2_9b.*`; UltraReal nur für Details
- Belege: `reports/system_audit.md`, `workflows/flux2/9b_*.json`

### 2026-11-29 – FLUX.2 Klein 9B (GGUF Q8_0) – Realismus-Prompt, 1 Referenz
- System: CachyOS
- Setup: `flux-2-klein-9b-Q8_0.gguf` (unsloth, ca. 10 GB) + `qwen_3_8b_fp8mixed` + `flux2-vae`, ReferenceLatent, 4 Schritte, 1280x720, Seed 77; Prompt „unedited candid smartphone snapshot, natural flat lighting, no filter …“
- Ergebnis: gut – wirkt wie ein echtes iPhone-Foto, Identität gut (Kopf-Tattoo, Zopfbart, Arm-Tattoos, Brille)
- Stärken / Schwächen: von Haus aus fotografischer als Qwen; Lizenz Klein 9B nicht-kommerziell
- Laufzeit / VRAM: 22–29 s
- Empfehlung: einsetzen für fotografische Szenen (nur privat/nicht-kommerziell)
- Belege: `reports/system_audit.md`

### 2026-11-29 – Qwen mit/ohne Lightning, Prompt-Wörter „cinematic“ vs. „unedited snapshot“ – AI-Look
- System: CachyOS
- Setup: `qwen.multiref.2`, Seed 77, 1280x720: V0 „cinematic, sunset glow, dramatic“ + Lightning, V1 „unedited candid smartphone snapshot, flat overcast light, no filter, no HDR“ + Lightning, V2 wie V1 ohne Lightning (20 Schritte, CFG 4, Negativ-Prompt)
- Ergebnis: V0 schlecht (typischer AI-Filter, übersättigt Orange/Teal); V1 gut (deutlich natürlicher); V2 brauchbar (am fotografischsten, aber Identität/Kopf-Tattoo driften)
- Stärken / Schwächen: Hauptfaktor des AI-Looks ist der Prompt; Lightning glättet leicht
- Laufzeit / VRAM: 63 s / 54 s / 400 s
- Empfehlung: einsetzen Prompt-Regeln (`roles.FILTER_WORDS`, `--realism`); nicht einsetzen Qwen ohne Lightning
- Belege: `reports/system_audit.md`, `docs/PROMPT_LEITFADEN.md`

### 2026-11-29 – Qwen – Ort zuerst + Ortsmerkmale im Prompt; Referenzreihenfolge
- System: CachyOS
- Setup: `qwen.multiref.3`, Ort-Referenz zuerst, Mauer/Skyline im Text genannt, Seed 42
- Ergebnis: gut – Ort jetzt korrekt (Backsteinmauer, Skyline, Rohr), Kade nah dran; Shirt wurde Weste-Mischform
- Stärken / Schwächen: Qwen übernimmt Orte nur gut, wenn Ortsmerkmale im Text stehen
- Laufzeit / VRAM: 54–70 s
- Empfehlung: einsetzen mit genannten Ortsmerkmalen
- Belege: `reports/system_audit.md`

### 2026-11-29 – FLUX.2 Klein 4B – 3 Referenzen (Kade + Bass + Dach)
- System: CachyOS
- Setup: `flux2.multiref.3`, 16:9, Seed 41
- Ergebnis: brauchbar – Ort sehr treu (inkl. Nebendinge: Verstärker, Drums, Palette), Bass matt wie Referenz, Kade aber klein und weniger detailreich; Gesichtsähnlichkeit nur 0,31
- Stärken / Schwächen: Ortstreue hoch, Person schwach
- Laufzeit / VRAM: nicht gemessen
- Empfehlung: nicht einsetzen für Personen mit Ort
- Belege: `reports/system_audit.md`

### 2026-11-29 – flux2.refine (RealESRGAN x2 + Klein-4B-Detail-Durchlauf)
- System: CachyOS
- Setup: `workflows/flux2/refine_upscale_detail.json`, 2× Upscale auf ca. 2 MP, Denoise 0,25/0,35/0,45 (Standard 0,30), Bild als eigene Referenz, Seed 31
- Ergebnis: gut – 720x1280 → 1088x1936, mehr Detail in Bart/Haut; Glatze/Kopf-Tattoo/Brille identisch; Denoise 0,25 und 0,45 kaum unterscheidbar; erhält auch Puppenstil
- Stärken / Schwächen: schnell, stabil
- Laufzeit / VRAM: 43–56 s
- Empfehlung: einsetzen als Nachschärfung
- Belege: `docs/PHASE2_BERICHT.md`

### 2026-11-29 – Phase-2-Integrationsläufe über die Studio-CLI (Qwen 3 Refs/1 Ref, Klein 4B 2 Refs, Text-zu-Bild-Set, Segment-Swap)
- System: CachyOS
- Setup: `qwen.multiref.3` (Kade + Bass + Dach, 16:9), `qwen.multiref.1` (9:16), `flux2.multiref.2`, `flux2.text_to_image` (LOC-A 1536x864), `qwen.segment_swap`
- Ergebnis: gut – Identität und Bass gut, Ort bei 3 Refs nur grob (keine Mauer/Skyline), FLUX Bass glitzernd statt matt (weniger referenztreu als Qwen), Set gut
- Stärken / Schwächen: Qwen referenztreuer bei Objekten, FLUX schneller
- Laufzeit / VRAM: 18–70 s
- Empfehlung: Qwen für Referenztreue, 4B für Entwürfe/Sets
- Belege: `docs/PHASE2_BERICHT.md`

### 2026-11-29 – Civitai-Workflows (Swap Anything, Segment Inpaint 2511, Multi-view Character) – Auswertung
- System: CachyOS
- Setup: Zips über das angemeldete Browserfenster geholt, JSONs gegen `object_info` der neuen ComfyUI geprüft (nicht ausgeführt)
- Ergebnis: nicht geeignet unverändert – brauchen 14+ Custom-Node-Pakete (easy-use, LayerStyle, rgthree, Crystools, SAM3-Pakete …) bzw. ein NSFW-Checkpoint (`Qwen-Rapid-AIO-NSFW-v23`); Ideen nachgebaut (siehe Segment-Swap)
- Stärken / Schwächen: Segment Inpaint bildet Referenzschutz/Korrektur gut ab
- Laufzeit / VRAM: nicht gelaufen
- Empfehlung: nur als Ideenquelle; JSONs liegen außerhalb des Repos (`~/no0bz-reference-studio-comfyui/vorlagen_civitai/`, Lizenz unklar)
- Belege: `reports/system_audit.md`

### 2026-11-29 – Segment-Swap (SAM3.1 `sam3.1_multiplex_fp16` + Qwen-Edit + Composite) – Objekt-Tausch (Bass)
- System: CachyOS
- Setup: `workflows/qwen/segment_swap.json`, Text „bass guitar“, Grow 16/Blur 12, Referenz `BASS_kade`, Seed 7
- Ergebnis: gut – Maske sehr genau (ein kleiner Fehlpunkt), Bass ersetzt, Rest pixelgleich; bei Kleidung schlechter (siehe Outfit-Tausch)
- Stärken / Schwächen: erhält alles außerhalb der Maske (Referenzschutz); weicher Hof bei breiter Maske
- Laufzeit / VRAM: 62 s
- Empfehlung: einsetzen für Objekte; Maske eng halten
- Belege: `reports/system_audit.md`, `workflows/qwen/segment_swap.json`

### 2026-11-29 – Qwen Multiple-Angles-LoRA (fal, Apache-2.0, 281 MB) – Profilansicht
- System: CachyOS
- Setup: `qwen.camera_angle`, `<sks> right side view eye-level shot medium shot`, 1 Referenz, Seed 424242 (Variante C)
- Ergebnis: brauchbar – Profil sauber, Tattoos erhalten, aber erfundener Zopf am Hinterkopf
- Stärken / Schwächen: QC-Fall „erfundene Details bei neuen Ansichten“
- Laufzeit / VRAM: 50 s
- Empfehlung: einsetzen mit QC-Prüfung
- Belege: `reports/system_audit.md`

### 2026-11-29 – Qwen – offizielle Zutaten (MultiReferenceLatentMethod, CFGNorm, Shift 3.1) gegen Basis
- System: CachyOS
- Setup: A Basis (Shift 3,0) gegen B (`FluxKontextMultiReferenceLatentMethod` index_timestep_zero, `CFGNorm`, Shift 3,1), `qwen.multiref.2`, Seed 424242
- Ergebnis: gut – optisch gleichwertig, B schneller
- Stärken / Schwächen: kein Qualitätsunterschied, aber weniger Zeit
- Laufzeit / VRAM: A 74 s, B 48 s
- Empfehlung: B als Standard (`workflows/qwen/multiref_*`)
- Belege: `reports/system_audit.md`

### 2026-11-29 – Qwen-Image-Edit-2511 (GGUF Q5_K_M + Lightning-4-Step) – 2 Referenzen (Person + Objekt)
- System: CachyOS
- Setup: `qwen-image-edit-2511-Q5_K_M.gguf` + Lightning-LoRA 1,0 + `qwen_2.5_vl_7b_fp8_scaled` + `qwen_image_vae`, ComfyUI-GGUF, `TextEncodeQwenImageEditPlus`, 4 Schritte, CFG 1, Seed 42
- Ergebnis: gut – Kopf-Tattoo, Bart, Brille, Arm-Tattoos erhalten, Bass aus Referenz 2 (5 Saiten)
- Stärken / Schwächen: Ausgabegröße folgt Referenz 1, wenn das Latent aus dem Bild kommt (für 16:9/9:16 leeres Latent nötig)
- Laufzeit / VRAM: 68 s
- Empfehlung: einsetzen für Referenz- und Objekttreue
- Belege: `reports/system_audit.md`

### 2026-11-29 – FLUX.2 Klein 4B (fp8, destilliert) – 1 Referenz, Charakter in neuer Szene
- System: CachyOS
- Setup: `flux-2-klein-4b-fp8` + `qwen_3_4b` (Typ flux2) + `flux2-vae`, ReferenceLatent, 4 Schritte, CFG 1, euler, 768x1344, Seed 42
- Ergebnis: gut – Glatze, Bart, Zopf, Tattoos, Stulpen, Brille übernommen, Kopf-Tattoo schwach
- Stärken / Schwächen: schnell
- Laufzeit / VRAM: 22 s
- Empfehlung: einsetzen für schnelle Entwürfe
- Belege: `reports/system_audit.md`

## Recherche ohne Test (nicht geladen, nicht gemessen)

Siehe `docs/IDEEN_SAMMLUNG.md`: Puppen-/Stil-LoRAs (MuppetShow Style Klein 4B, British Claymation Klein 9B, Qwen Edit Figure Maker),
weitere Bildmodelle (MOSS Image, Z-Image Turbo, Qwen-Image 2.x, Flux.3 nur als API-Node). Ein eigenes LoRA-Training wurde vom Benutzer verworfen.
