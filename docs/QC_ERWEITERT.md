# Quality Control über das Gesicht hinaus (Phase 4, 2026-12-06)

Modul `src/no0bz_production_studio/qc/checks.py`. Alles sind **Hinweise**: keine automatische Freigabe, Ablehnung oder Korrektur (Übergabedokument Abschnitt 14). Die Gesichtsmetrik bleibt getrennt (`qc/face.py`, `docs/QC_FACE.md`).

## Aufruf
- CLI: `python -m no0bz_production_studio.cli qc-check BILD --format 16:9 --ref location:PFAD --ref object:PFAD:NAME`
- API: `POST /api/qc/check {"path": "<Ergebnis-Pfad>"}`; liest Format und Referenzen aus dem Sidecar, speichert das Ergebnis in `.review.json` unter `qc_check` (der Freigabestatus bleibt unverändert). Ohne CLIP-Modelle werden Referenzvergleiche als „nicht geprüft“ gemeldet.
- Statuswerte: `ok`, `unsicher`, `abweichung`, `nicht_geprueft`; dazu ein Gesamtwert und Korrekturvorschläge als Text.

## Oberfläche
Ergebnis-Dialog, Block „Qualitätsprüfung“ unter der Gesichtsmetrik (`components/QcCheck.svelte`): Knopf „Prüfen“/„Neu prüfen“, Gesamtstatus, je Prüfung Wert und Status als Symbol plus Text, Hinweise und Vorschläge, dazu die Grenzen. Gespeicherte Ergebnisse erscheinen beim nächsten Öffnen. Im Browser-Pane an einer isolierten Datenkopie geprüft (Ergebnis „passt“ mit Ort und Objekt; Pixel-Art als „unsicher“; 375 px ohne seitliches Scrollen). Auch „weicht ab“, „unsicher“, 375 px, helle Darstellung und der Korrekturdialog bei 375 px geprüft. **Nicht geprüft:** fehlende CLIP-Modelle in der Oberfläche (nur Unit-Test der Backend-Antwort), andere Browser, Windows.

## Korrekturlauf (nach Bestätigung)
Im Block „Qualitätsprüfung“ unter „Korrektur vorbereiten“: Referenz (Ort, Objekt oder Kleidung dieses Bildes) wählen, englisches Stichwort für den zu ersetzenden Bereich eingeben, „Weiter“, dann ausdrücklich „Ja, Korrektur starten“. API `POST /api/qc/fix {path, ref_index, segment, max_objects?, seed?}` reiht `qwen.segment_swap` ein (Bild 1 = dieses Ergebnis, Bild 2 = Referenz, `SEGMENT`, eigener Prompt). `max_objects` (1–8, Standard 1, in der Oberfläche „Wie viele Treffer je Stichwort?“) erlaubt mehrere Treffer je Stichwort (`chair:4`); bei 1 geht das Stichwort ohne `:1` an SAM3, weil ComfyUI ein einzelnes `chair:1` als Text weiterreicht und dann nichts findet. Seit 2026-12-10 hat das Ergebnis die **Originalgröße**: SAM3 maskiert das Original; seit Version 1.2.0 schneidet der Workflow einen Ausschnitt um die Maske aus (Rand für Kontext, AusBoss „Crop For Inpaint“), Qwen bearbeitet nur diesen Ausschnitt mit ca. 1 MP, „Stitch Inpaint“ setzt ihn nur im Maskenbereich zurück; außerhalb der weichen Maskenkante bleibt das Bild pixelgleich. Bei einem einzelnen Objekt ist der Bereich dadurch fast so scharf wie das Original; bei mehreren weit verteilten Treffern wird ein gemeinsamer Ausschnitt gebildet und der Gewinn entfällt. Es entsteht immer ein **neues, ungeprüftes Bild** `<Name>_korrektur`; das Original und sein Sidecar bleiben unverändert, im `.review.json` steht nur der Vermerk `qc_fix`. Es gibt keine Schleife: ein Klick, ein Auftrag. Echter Test 2026-12-06: Buch durch rote Tasse in 74 s, Rest des Bildes auf Sicht unverändert (`docs/knowledge/modelltests.md`). Inhaltsregeln und VRAM-Prüfung gelten wie bei jedem Auftrag; Ergebnisse aus Kinder-/Jugend-Karten werden abgelehnt (Segment-Swap ist nicht `youth_safe`).

## Schrift entfernen oder ersetzen (nach Bestätigung, 2026-12-10)
Im Block „Qualitätsprüfung“ unter „Schrift entfernen oder ersetzen“ (aufgeklappt, wenn die Textprüfung „unsicher“ meldet): englische Stichwörter für die Maske (Standard „lettering, shop sign, text“), optional ein neuer Text (höchstens 40 Zeichen), „Weiter“, dann „Ja, starten“. API `POST /api/qc/clean-text {path, segment?, text?, max_objects?, seed?}` reiht `qwen.segment_clean.1` ein: SAM3 maskiert jedes Stichwort mit bis zu `max_objects` Treffern (1–8, Standard 8, in der Oberfläche „Wie viele Treffer je Stichwort?“; `sign:8`, bei 1 nur das Stichwort ohne `:1`; ohne `:N` liefert SAM3 in ComfyUI nur einen). Für einen Wunschtext auf einem einzelnen Plakat 1 wählen: kleiner Ausschnitt, deutlich schärfer, Qwen-Edit entfernt die Schrift bzw. schreibt den Text, übernommen wird nur der Maskenbereich. Ergebnis: neues, ungeprüftes Bild `<Name>_schrift` in **Originalgröße** (seit 2026-12-10; Maske auf dem Original; seit 1.2.0 bearbeitet Qwen nur einen Ausschnitt um alle Treffer mit ca. 1 MP – liegen die Treffer nah beieinander, ist der Bereich deutlich schärfer als in 1.1.0, liegen sie quer über das Bild verteilt, bleibt er etwas weicher; Messwerte in `docs/knowledge/modelltests.md`), Original unverändert, Vermerk `qc_text_fix` im `.review.json`. Grenzen: Wunschtext landet auf allen erkannten Schildern; Kreidetafeln und Plattenhüllen nur teilweise; Test an 4 Bildern (`docs/knowledge/modelltests.md`).

## Prüfungen und Zuverlässigkeit
| Bereich | Verfahren | Stand |
|---|---|---|
| Ausgabeformat | Seitenverhältnis gegen Auftrag (Toleranz 1,5 %) | zuverlässig; ohne Zielformat „nicht geprüft“ |
| Schärfe | Varianz des Laplace-Bildes (Grau, lange Seite 1024), <40 Abweichung, <100 unsicher | an 120 Bildern kalibriert (Median 586, 5 % unter 176); **keine echten Fehlerbilder**; flache Bilder mit weißem Hintergrund fallen durch (Tasse: 25) |
| Belichtung | Anteil Schwarz/Weiß >50 % unsicher, Kontrast (Std) <12 Abweichung | Stile mit weißem Hintergrund erreichen bis 74 %, deshalb nur „unsicher“ mit Hinweis |
| Ort | CLIP-Kosinus Gesamtbild: ≥0,88 passt, ≥0,80 unsicher | gleiche Szene 0,89–0,99, fremde 0,50–0,79; **vorläufig**, nur zwei Orte getestet |
| Objekt, Kleidung | CLIP, bester Ausschnitt | **trennt nicht** (passend 0,59, unpassend 0,49–0,64): nur Wert, kein Urteil |
| Licht, Stil | Helligkeit, Kontrast, Sättigung, Mittelfarbe, Abstand ≤0,10 passt, ≤0,20 unsicher | erkennt nur grobe Abweichungen (Pixel-Art gegen Foto 0,3); ähnliche Stimmung fremder Szenen nicht unterscheidbar |
| Charakter | Gesichtsmetrik (`qc/face.py`) | unverändert |
| Komposition | Gesicht am Bildrand abgeschnitten (Gesichtsrechteck ragt >8 % seiner Größe über den Rand; Gesichter <40 px zählen nicht), braucht InsightFace | an einem Bild mit künstlich beschnittenen Varianten geprüft (2 von 4 erkannt, bei den anderen 2 findet der Detektor gar kein Gesicht mehr: „nicht beurteilt“); freie Komposition (Drittelregel, Bildaufteilung) wird **nicht** bewertet |
| Kompression | Kantenstärke an 8×8-Blockgrenzen gegen innerhalb der Blöcke (Originalauflösung, Mittelausschnitt bis 1024 px), >1,25 unsicher, >2,0 Abweichung | an 60 Bildern kalibriert (Original Median 1,00, p95 1,06, max 1,43; JPEG q60 ab 1,24, q30 ab 1,45, q8 ab 2,2); trennt JPEG-Raster zuverlässig, erkennt aber nur Blockraster, nicht andere Artefakte; q60 liegt an der Schwelle (teils „passt“) |
| Text | Tesseract, ganzes Bild (lange Seite 1280), nur Wörter ≥3 Buchstaben mit Konfidenz ≥70, Hinweis „unsicher“ | an 30 echten Bildern **kein Fehlalarm**; eingeblendeter Text nur zu etwa 40–60 % gefunden (kleine und Serifenschrift oft nicht; seit 2026-12-09 zusätzlich ein zweiter Durchgang mit 3×3 vergrößerten Kacheln, wenn das Ganzbild nichts findet (ca. 3 s; fand echte Albumtitel im Plattenladen, die das Ganzbild übersah). **Grenzen:** einzelne Buchstaben (großes „A“ auf Kassette, Flasche, Buch) und verzerrte Schilderschrift werden nicht erkannt: eine Lockerung auf Einzelbuchstaben brachte 5 von 30 Fehlalarme bei echten Bildern, bei den bekannten Buchstaben-Bildern fand sie nur 1 von 5; bei 12 Orte-Bildern mit Schildern fand die Kachelsuche 3. **Sprachdatei nachgemessen (2026-12-09, `tesseract-data-eng` installiert):** mit `eng` nicht besser (Orte mit Schildern 1 von 12 statt 3, Einzelbuchstaben weiter 1 von 8, einige Treffer aus Zeichenmüll), echter Text im Plattenladen wird gleich gefunden. Die Sprachdatei ist also nicht der Hebel, Tesseract ist hier an seiner Grenze; Schilderschrift bräuchte ein anderes Verfahren (z. B. ein Vision-Sprachmodell), das nicht eingerichtet ist; auf diesem Rechner nur die Sprachdatei `afr` (lateinische Schrift) installiert, ohne Tesseract „nicht geprüft“ |
| Text (optional) | Lokales Vision-Modell über Ollama (`qwen3-vl:4b`), Einstellung „Bildmodell für die Textprüfung“, ersetzt Tesseract wenn gewählt und erreichbar (sonst Rückfall auf Tesseract) | am Testsatz (72 Bilder): bekannte Einzelbuchstaben 5/5, Schilder 11/12, sauber 0/16 Fehlalarme; erste Prüfung 5–31 s (Modell laden), Folgeprüfungen 2–4 s (Modell bleibt 10 Minuten geladen, ca. 4,2 GB VRAM; beim Start eines ComfyUI-Auftrags entlädt das Studio es automatisch, geprüft mit `ollama ps`); Bilder nur an den lokalen Ollama; kann irren (Hinweis, kein Urteil) |
| Frisur | **bewusst nicht umgesetzt** | bräuchte eine Haar-Segmentierung (SAM3.1 über ComfyUI) und eine belastbare Vergleichsmetrik; der Bildvergleich trennt schon bei Objekten nicht, deshalb wäre ein Urteil geraten |

## Kalibrierung der Bildfehler an künstlich verschlechterten Bildern (2026-12-06)
40 echte Ergebnisbilder, je verändert (Schärfe-Prüfung, Schwelle 40/100):
| Veränderung | Median | passt | unsicher | weicht ab |
|---|---|---|---|---|
| Original | 583 | 39 | 1 | 0 |
| Weichzeichnen r=1 | 67 | 11 | 20 | 9 |
| Weichzeichnen r=2 | 11 | 1 | 0 | 39 |
| Weichzeichnen r=3 | 5 | 0 | 1 | 39 |
| Weichzeichnen r=5 und 8 | 2 | 0 | 0 | 40 |
| aus halber Größe hochskaliert | 40 | 6 | 14 | 20 |
| aus Viertelgröße hochskaliert | 12 | 1 | 0 | 39 |
| JPEG Qualität 8 | 343 | 39 | 0 | 1 |
Starke Unschärfe und Hochskalieren werden zuverlässig erkannt, leichte Unschärfe (r=1) meist als „unsicher“. **Nicht von der Schärfe erkannt:** JPEG-Blockartefakte (dafür gibt es seit 2026-12-09 die Prüfung „Kompression“), Rauschen, Verzerrungen, Anatomiefehler (z. B. Finger), Textreste (dafür die Prüfung „Text“).

## Korrekturvorschläge
Nur Text, der auf vorhandene Workflows verweist (Ort/Objekt: Segment-Swap, Kleidung: Klein-9B-Edit, Licht/Stil: Neuerzeugung/Refine). Nichts wird ausgeführt; ein Korrekturlauf braucht weiter die Bestätigung des Benutzers.

## Offen
- Korrekturlauf mit echtem ComfyUI nur für ein Objekt (Buch durch Tasse) getestet, nicht für Ort oder Kleidung; ein falsches Stichwort wird ohne Warnung auf ein ähnliches Objekt angewendet.
- **Rauschen** wird bewusst nicht geprüft: die Schätzung (Immerkaer) trennt nicht (Originale Median 1,4, p95 4,4, max 8,1; künstliches Rauschen σ=3: 2,7, σ=6: 4,4), weil Textur und Rauschen ununterscheidbar sind.
- **Anatomiefehler** (Finger, Gliedmaßen) werden nicht erkannt; das bräuchte ein Pose-/Vision-Modell und eine Kalibrierung an echten Fehlerbildern (nicht vorhanden). Die Prüfung „Text“ findet nur etwa die Hälfte eingeblendeter Schrift.
- Frisur und freie Komposition sind bewusst nicht umgesetzt (siehe Tabelle).
- Korrektur per Segment-Swap (Ort/Objekt/Kleidung) und „Schrift entfernen“; Segment-Swap ersetzt je Stichwort nur ein Objekt (SAM3-Standard, siehe oben); Licht und Stil haben keinen Korrekturlauf, Personen die Gesichts-Korrektur.
- Schwellen mit mehr Orten und echten Fehlerbildern nachschärfen; Objekt-/Kleidungsvergleich bräuchte Segmentierung (SAM3.1) statt Ausschnitten.
- Frisur und Bildkomposition.
