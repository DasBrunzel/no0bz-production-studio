# Charakter-Editor (Entwurf, 2026-12-01)

Status: **Stufe 1 (Referenzpaket aus einem Foto) und Stufe 2 (neue Figur aus einer Beschreibung: Runden mit je 4 Varianten, Körperbau-Regler, Karte anlegen) gebaut und getestet am 2026-12-01. „Mehr davon“ aus einer Variante gebaut (2026-12-01). Export, Ref2Video-Clip, Upscale-Schritt, Kinder-/Jugend-Modus und Gesichts-Korrektur für Clips gebaut (2026-12-01).** Grundlagen: `docs/IDEEN_SAMMLUNG.md` (Idee 1, 1b, 1c), Modelltests vom 2026-12-01 in `docs/knowledge/modelltests.md`, Regeln in `docs/CONTENT_POLICY.md`.

## Ziel
Aus einem Foto oder einer Beschreibung entsteht eine **Figur** (Kartei-Karte) und daraus ein **Referenzpaket** für Szenen und für Ref2Video (MiniMax H3): Charakterbogen, Close-ups, Ausdrücke. Jede Änderung ist ein neuer Generierungslauf; kein Echtzeit-Editor. Freigabe nur durch Klick des Benutzers, keine automatischen Schleifen.

## Ablauf (Erwachsenen-Modus zuerst)
1. **Start** – zwei Einstiege:
   - **A. Aus einem Foto** (eigene Person oder mit Zustimmung; Herkunft „Foto einer realen Person“, nur SFW): ein Ganzkörperfoto genügt.
   - **B. Aus einer Beschreibung** (erfundene Figur, Alter ab 18, Herkunft „Erfundene Figur“): Varianten-Runde.
2. **Varianten-Runde (nur B)**: 4–6 Bilder aus Text (Klein 9B oder Krea 2 Turbo, ca. 25–35 s je Bild), feste Seeds je Runde. Der Benutzer wählt eines; „mehr davon“ erzeugt neue Varianten aus der Auswahl (Krea Identity Edit, 145 s je Bild, Gesichtstreue 0,7–0,8). Bausteine als Auswahlfelder mit Freitext: Gesicht, Haare, Haut, Alter (ab 18), Körperbau, Outfit, Make-up, Tattoos. **Körperbau-Regler** = Krea-2-Gewichtsslider (-4 bis +4) **nur in dieser Phase** (im Text-zu-Bild stark wirksam, mit Identity Edit wirkungslos, ändert aber auch das Gesicht).
3. **Fixieren**: Benutzer gibt das Hauptbild frei → Karte wird angelegt (Name, Alter ab 18, Herkunft, Beschreibung aus den Bausteinen, Hauptbild); Gesichts-Referenz (Metrik) wird festgehalten.
4. **Referenzpaket** (je ein Auftrag in der Warteschlange, Ergebnis nur mit Freigabe ablegen):
   - Charakterbogen vier Ansichten (H3 `h3.charsheet.1`, ca. 8 Min, 3072×1536).
   - Close-ups (`h3.charsheet_closeups.2`, ca. 6 Min), optional Ausdrücke (ca. 6 Min), optional Upscale (`seedvr2.upscale.1`, 20–30 s).
   - Optional Outfit-Varianten (Qwen 2.1 Outfit-Swap-LoRA, ca. 130 s) und Stil-Varianten (Klein-/Krea-Stil-LoRAs).
   - Ergebnis: Dateien in der Kartenmappe mit Ansichts-Namen, Gesichtswerte je Ansicht (Anzeige).
5. **Export** für Ref2Video: Ordner mit Bogen, Close-ups, Ausdrücken und Liste (Anzahl, Format) nach Vorgaben von MiniMax H3 (Bildlimit 9 laut Drittseiten, offizielle MiniMax-Doku nicht gefunden; siehe Stand Export).

## Bausteine aus den Tests (gemessen)
| Schritt | Workflow | Zeit | Gesicht (Metrik) |
|---|---|---|---|
| Text-zu-Bild | `flux2_9b.text_to_image`, `krea2.weight_slider.0` | 25–45 s | – |
| Körperbau-Regler | `krea2.weight_slider.0` | 35 s | Gesicht ändert sich |
| Ähnliche Variante / Tausch | `krea2.identity_edit.2` | 145 s | 0,78 |
| Charakterbogen | `h3.charsheet.1` | 8 Min | vorn 0,74/0,68 |
| Close-ups, Ausdrücke | `h3.charsheet_closeups.2` | 6 Min | vorn 0,80/0,68 |
| Upscale | `seedvr2.upscale.1` | 20–30 s | ca. ±0,07 |
| Outfit | `qwen21.edit_lora.2` + Outfit-LoRA | 130 s | – |

## Grenzen und Regeln
- Erwachsenen-Modus: Alter fest ab 18, nur SFW-Pakete; Erwachsenen-Inhalt weiter nur für erfundene Erwachsene über die bestehenden Regeln, nicht Teil des Editors. Fotos realer Personen: nie Erwachsenen-Inhalt.
- Kinder-/Jugend-Modus: getrennt (Modul `character_youth`), siehe Abschnitt "Stand Kinder-/Jugend-Modus".
- Körperbau-Regler wirkt nur vor dem Fixieren; nachträgliche Änderungen = neue Varianten-Runde.
- H3 mit 5 und mehr Referenzen auf 8 GB grenzwertig; Paket-Schritte laufen nacheinander, nicht parallel.
- Kein LoRA-Training (Entscheidung 2026-11-29).

## Technische Skizze
- Modul `character` (Seite „Charakter“, bereits angelegt) bekommt den Editor als Assistent mit Schritten 1–5; der Zustand liegt als `editor.json` in der Kartenmappe (Runden, Auswahl, Seeds, Auftrags-IDs).
- Backend: `/api/character/*` (Runde starten, Auswahl, fixieren, Paket-Schritt starten, Export); alle Läufe über die vorhandene Warteschlange (Jobs, Abbrechen, Verlauf), Inhaltsprüfung wie bisher.
- Frontend: Svelte-Assistent im Stil der übrigen Seiten, Ergebnisse mit den vorhandenen Betrachtern (Vergleich A/B, Gesichtsmarkierung).

## Stand Stufe 2 (2026-12-01)
- Seite „Charakter“ → „Neue Figur“: Name, Alter (18 bis 120), Typ (Mann/Frau/Person), acht Textbausteine (Gesicht, Haare, Haut, Körperbau, Outfit, Make-up, Tattoos, Sonstiges), Körperbau-Regler (-6 bis +6, Krea 2 Turbo mit Gewichts-Slider).
- Runde = 4 Bilder (ca. 2 bis 3 Minuten, ein Auftrag in der Warteschlange), neue Runden beliebig bis 12; Auswahl und „Fixieren“ nur per Klick; Fixieren legt die Karte (erfundene Figur, Alter, Kategorie Charakter, Beschreibung aus den Bausteinen) und eine Kopie des Ganzkörperbildes an, danach geht es mit dem Referenzpaket (Stufe 1) weiter.
- Regeln: alle Eingaben werden auf sexuelle Begriffe, Badebekleidung/Entkleiden und Hinweise auf Minderjährige geprüft; nur Erwachsene, nur jugendfrei.
- Beobachtung: Die vier Varianten einer Runde sehen sich bei gleichem Prompt sehr ähnlich (gleiche Beschreibung, nur andere Seeds). Mehr Vielfalt entsteht über geänderte Bausteine oder neue Runden. 
- **„Mehr davon“**: Knopf an jeder Variante, erzeugt 2 neue Bilder derselben Person (Krea Identity Edit `krea2.identity_edit.2`, das gewählte Bild als Szene und als Person, Anweisung „same person, slightly different relaxed pose“), ca. 5 Minuten, zählt als eigene Runde (max. 12). Vorversuch: diese Anweisung liefert dieselbe Person mit leicht anderer Haltung; die Anweisung „Replace the person with this person“ liefert fast eine Kopie. Der Körperbau-Regler wirkt hier nicht. Der Weg über die Oberfläche und die Warteschlange ist per Unit-Test geprüft; der Workflow selbst lief real über die Kommandozeile.

## Stand Export für Ref2Video (2026-12-01)
- Unten auf der Editor-Seite einer Karte: Auswahl aus den **freigegebenen** Bildern (Ausgangsfoto, Charakterbogen, vier Close-ups, vier Ausdrücke), höchstens 9, Reihenfolge der Klicks = Bildnummer. Vorauswahl: Foto, Bogen, vier Close-ups, ein Ausdruck.
- Die Close-up- und Ausdrucks-Reihen (3072x768, Verhältnis 4:1) liegen außerhalb des Seitenverhältnisses 0,4 bis 2,5 und werden in einzelne Quadrate (768x768) zerlegt; der Bogen (2:1) geht ganz. Geprüft werden Kante 256 bis 5760 px, Verhältnis, höchstens 30 MB je Bild.
- Ergebnis: neuer Ordner `Export_Ref2Video` (bei Wiederholung `_2`, `_3`, nie überschrieben) in der Kartenmappe mit nummerierten PNGs und `liste.md`. Originale bleiben unverändert.
- Vorgaben stammen von Drittseiten (Hugging Face, Runway, fal, ComfyUI-Node-Doku: 9 Bilder, 12 Dateien gesamt mit Video/Audio); Pixel- und MB-Grenzen nur aus einer unbestätigten Seite. Nicht geprüft: tatsächlicher Upload bei MiniMax oder lokaler H3-Ref2VA-Video-Lauf mit dem Paket.
- Hinweis: Ref2Video wird im Studio selbst noch nicht erzeugt; der Export bereitet die Bilder für ein Video-Werkzeug vor.

## Stand Ref2Video-Clip im Studio (2026-12-01)
- Unter dem Export auf der Editor-Seite: aus den gewählten Bildern (2 bis 5) einen kurzen Clip erzeugen (Handlung als Freitext, Größe klein 640x352 oder mittel 1152x640, Länge 22/39/56 Bilder = ca. 1/1,6/2,3 s, ohne Ton). Ein Auftrag in der Warteschlange (Workflow `h3.ref2video.<Anzahl>`, Turbo-LoRA, 4 Schritte), Zustand in `editor.json` (`videos`).
- Ablage: Das Ergebnis ist das Standbild (PNG, Sidecar-JSON, Feld `video`); der Clip liegt als MP4 mit gleichem Namen daneben. Der Betrachter spielt den Clip ab (`/api/result-video`, Teilabrufe); Freigabe/Ablehnung/Papierkorb gelten für den ganzen Eintrag. Quadrat-Zuschnitte der Close-ups liegen unter `<data_dir>/_charakter/video_refs/`.
- Regeln: dieselben Inhaltsregeln wie der Editor (Handlung ohne sexuelle Begriffe, Badebekleidung, Hinweise auf Minderjährige; Kinder-/Jugend-Karten gesperrt; Herkunft und Alter kommen von den Quelldateien der Karte).
- Real geprüft: 5 Referenzen, 640x352, 39 Bilder, 86 s über das Studio. Nicht geprüft: 1152x640 und 56 Bilder über das Studio, Windows, Clips mit Ton.

## Stand Upscale-Schritt (2026-12-01)
- Editor-Seite, Bereich "Hochskalieren (2x, SeedVR2, optional)": je Paketbild (Ausgangsfoto, Close-ups, Ausdrücke; nicht der ganze Bogen, 6144x3072 passt nicht in 8 GB) ein Knopf. Ein Auftrag (`seedvr2.upscale.1`, ca. 30 s), Ergebnis ungeprüft bis zum Klick "Freigeben" (Kopie in die Kartenmappe als `<Karte>_<Bild>_2x.png`, Gruppe "Referenzpaket"; "Verwerfen" legt nichts ab). Zustand in `editor.json` (`upscales`).
- Freigegebene hochskalierte Bilder erscheinen im Export und in der Clip-Auswahl als eigene Bilder ("... 2x hochskaliert"); die Originale bleiben.
- Real geprüft über das Studio: Close-up vorn 768x768 → 1536x1536, Gesichtsmetrik zum Foto 0,651 → 0,638. Nicht geprüft: Ausdrücke/Foto über die Oberfläche, Windows.

## Stand Kinder-/Jugend-Modus (2026-12-01)
Entscheidung des Benutzers: wahlweise Bilderbuch-Illustration oder Foto-Stil (fotorealistisch); eine erste, strengere Fassung nur mit Illustration wurde auf Wunsch um den Foto-Stil erweitert. Alle übrigen Sperren sind für beide Stile gleich.
- **Wo**: Charakter → "Kinder und Jugend" → "Neue Figur" (Entwurf, Runden mit je 4 Varianten, wählen, fixieren → Karte), danach Referenzpaket (Charakterbogen, Close-ups, Ausdrücke) und Export (nur Dateien kopieren/zuschneiden).
- **Eingaben**: Alter 4 bis 17, Typ Junge/Mädchen/Kind, fünf Felder (Gesicht, Haare, Haut, Kleidung, Sonstiges), je höchstens 100 Zeichen. Kein Körperbau-Regler, kein Make-up, keine Tattoos. Der Prompt enthält immer "fully dressed in everyday clothes".
- **Textprüfung** (`character_draft.check_youth`): Wortlisten der Inhaltsregeln (sexuelle Begriffe, Badebekleidung/Unterwäsche/Entkleiden) plus Körper-, Foto-/Realismus-, Schlafzimmer- und Enge-Kleidung-Begriffe; gilt für alle Felder, Name, Hintergrund, Details und Ausdrücke des Pakets.
- **Workflows (`youth_safe` und `youth_only`)**: `krea2.youth_t2i.0` (feste Aquarell-LoRA, Illustration), `krea2.youth_photo_t2i.0` (keine LoRA, Foto-Stil), `h3.charsheet.1`, `h3.charsheet_closeups.2` (Paket), `h3.ref2video.2` bis `.5` (Clip), `seedvr2.upscale.1`, `krea2.identity_edit.2` ("Mehr davon"), `flux2_9b.multiref.2` (Gesichts-Korrektur). `youth_only` heißt: Für Kinder-/Jugend-Karten nur mit dem Modul `character_youth` (Charakter > Kinder und Jugend) nutzbar, nicht über normales Erzeugen (`ensure_allowed`). Keine frei wählbare LoRA, keine freien Prompts außer den geprüften Feldern. Der Test `test_no_workflow_is_youth_safe_until_vetted` hält die Liste fest; alle anderen Workflows bleiben gesperrt.
- **Paket**: Der Stil steht in `editor.json` der Karte (`style`); bei Illustration werden die Foto-Wörter der H3-Prompts durch Aquarell-Illustration ersetzt, bei Foto-Stil bleibt der Foto-Prompt.
- **Gleiche Schritte wie bei Erwachsenen** (Stand 2026-12-01, alle live geprüft): Entwurf, Runden, "Mehr davon" (kindgerechte Anweisung je Stil), Fixieren, Charakterbogen, Close-ups, Ausdrücke, Hochskalieren, Ref2Video-Clip (Prompt je Stil, Handlung streng geprüft), Export, Gesichts-Korrektur (Bild und Clip). Gesichts-Korrektur nur für Ergebnisse aus dem Jugend-Bereich, ohne Zusatzanweisung und nur im Foto-Stil (bei Illustrationen erkennt die Gesichtserkennung keine Gesichter). Karten brauchen Herkunft "erfundene Figur"; keine Fotos echter Kinder als Vorlage, auch nicht im Paket-Schritt. Nur der Körperbau-Regler, Make-up und Tattoos fehlen bewusst.
- **Real geprüft** (Scratch-Server, alle Bilder angesehen): Illustration, Mädchen 9, und Foto-Stil, Junge 8 und Mädchen 7: Runden, "Mehr davon", Charakterbögen, Close-ups, Ausdrücke, Hochskalieren, Clips (Foto 1152x640 in 141 s, Illustration 640x352 in 63 s), Gesichts-Korrektur am Clip (0,475 → 0,883, 682 s für 22 Bilder) und am Einzelbild (0,466 → 0,883), Export. Ergebnisse unauffällig, alle vollständig bekleidet; Details in `docs/knowledge/modelltests.md`.
- **Grenze (ehrlich)**: Wortlisten sind nur ein Netz, `youth_safe` ist eine Freigabe des Studios, keine Garantie über das, was das Bildmodell zeichnet. Jedes Ergebnis prüft und gibt der Benutzer selbst frei; ein eingetragenes Alter belegt nicht, wie die Figur im Bild wirkt.

## Stand Gesichts-Korrektur für Clips (2026-12-01)
- Editor-Seite, bei jedem fertigen Clip: Auswahl eines Porträts (die Gesichts-Close-ups oder Ausdrücke aus dem Paket, als Quadrat) und Knopf "Gesicht korrigieren". Ein Auftrag (`/api/clips/face-fix`, Modul `clip_face_fix.py`): Bilder des Clips einzeln korrigieren, zu einem neuen Clip zusammensetzen; Ergebnis ist ein neuer, ungeprüfter Eintrag (Standbild + Clip), das Original bleibt.
- Dauer ca. 31 s je Bild (22 Bilder ca. 11 Minuten), höchstens 60 Bilder. Braucht `ffmpeg` und `ffprobe` im Pfad (Linux: Paket ffmpeg; Windows: ffmpeg in den PATH, ungetestet).
- Regeln: gesperrt für Kinder-/Jugend-Karten; die Referenz muss ein Porträt sein (Ganzkörperfoto liefert schlechte Ergebnisse, gemessen 0,37 → 0,07); Inhaltsregeln wie bei der Einzelbild-Korrektur.
- Messung: Ähnlichkeit 0,49 → 0,91, Flackern unverändert (Details in `docs/knowledge/modelltests.md`). Real geprüft über das Studio mit einem 6-Bilder-Clip (199 s). Nicht geprüft: Clips mit mehreren Gesichtern (es wird je Bild das größte korrigiert), Windows.
