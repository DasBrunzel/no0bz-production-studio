# Quality Control über das Gesicht hinaus (Phase 4, 2026-12-06)

Modul `src/no0bz_production_studio/qc/checks.py`. Alles sind **Hinweise**: keine automatische Freigabe, Ablehnung oder Korrektur (Übergabedokument Abschnitt 14). Die Gesichtsmetrik bleibt getrennt (`qc/face.py`, `docs/QC_FACE.md`).

## Aufruf
- CLI: `python -m no0bz_production_studio.cli qc-check BILD --format 16:9 --ref location:PFAD --ref object:PFAD:NAME`
- API: `POST /api/qc/check {"path": "<Ergebnis-Pfad>"}`; liest Format und Referenzen aus dem Sidecar, speichert das Ergebnis in `.review.json` unter `qc_check` (der Freigabestatus bleibt unverändert). Ohne CLIP-Modelle werden Referenzvergleiche als „nicht geprüft“ gemeldet.
- Statuswerte: `ok`, `unsicher`, `abweichung`, `nicht_geprueft`; dazu ein Gesamtwert und Korrekturvorschläge als Text.

## Oberfläche
Ergebnis-Dialog, Block „Qualitätsprüfung“ unter der Gesichtsmetrik (`components/QcCheck.svelte`): Knopf „Prüfen“/„Neu prüfen“, Gesamtstatus, je Prüfung Wert und Status als Symbol plus Text, Hinweise und Vorschläge, dazu die Grenzen. Gespeicherte Ergebnisse erscheinen beim nächsten Öffnen. Im Browser-Pane an einer isolierten Datenkopie geprüft (Ergebnis „passt“ mit Ort und Objekt; Pixel-Art als „unsicher“; 375 px ohne seitliches Scrollen). **Nicht geprüft:** Fall „weicht ab“ in der Oberfläche, fehlende CLIP-Modelle in der Oberfläche, helle Darstellung, Windows.

## Korrekturlauf (nach Bestätigung)
Im Block „Qualitätsprüfung“ unter „Korrektur vorbereiten“: Referenz (Ort, Objekt oder Kleidung dieses Bildes) wählen, englisches Stichwort für den zu ersetzenden Bereich eingeben, „Weiter“, dann ausdrücklich „Ja, Korrektur starten“. API `POST /api/qc/fix {path, ref_index, segment, seed?}` reiht `qwen.segment_swap` ein (Bild 1 = dieses Ergebnis, Bild 2 = Referenz, `SEGMENT`, eigener Prompt). Es entsteht immer ein **neues, ungeprüftes Bild** `<Name>_korrektur`; das Original und sein Sidecar bleiben unverändert, im `.review.json` steht nur der Vermerk `qc_fix`. Es gibt keine Schleife: ein Klick, ein Auftrag. Echter Test 2026-12-06: Buch durch rote Tasse in 74 s, Rest des Bildes auf Sicht unverändert (`docs/knowledge/modelltests.md`). Inhaltsregeln und VRAM-Prüfung gelten wie bei jedem Auftrag; Ergebnisse aus Kinder-/Jugend-Karten werden abgelehnt (Segment-Swap ist nicht `youth_safe`).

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
| Frisur, Komposition | nicht umgesetzt | offen |

## Korrekturvorschläge
Nur Text, der auf vorhandene Workflows verweist (Ort/Objekt: Segment-Swap, Kleidung: Klein-9B-Edit, Licht/Stil: Neuerzeugung/Refine). Nichts wird ausgeführt; ein Korrekturlauf braucht weiter die Bestätigung des Benutzers.

## Offen
- Korrekturlauf mit echtem ComfyUI nur für ein Objekt (Buch durch Tasse) getestet, nicht für Ort oder Kleidung; ein falsches Stichwort wird ohne Warnung auf ein ähnliches Objekt angewendet.
- Korrektur nur per Segment-Swap (Ort/Objekt/Kleidung); Licht und Stil haben keinen Korrekturlauf, Personen die Gesichts-Korrektur.
- Schwellen mit mehr Orten und echten Fehlerbildern nachschärfen; Objekt-/Kleidungsvergleich bräuchte Segmentierung (SAM3.1) statt Ausschnitten.
- Frisur und Bildkomposition.
