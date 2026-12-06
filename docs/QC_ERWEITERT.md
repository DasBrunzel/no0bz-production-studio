# Quality Control über das Gesicht hinaus (Phase 4, 2026-12-06)

Modul `src/no0bz_production_studio/qc/checks.py`. Alles sind **Hinweise**: keine automatische Freigabe, Ablehnung oder Korrektur (Übergabedokument Abschnitt 14). Die Gesichtsmetrik bleibt getrennt (`qc/face.py`, `docs/QC_FACE.md`).

## Aufruf
- CLI: `python -m no0bz_production_studio.cli qc-check BILD --format 16:9 --ref location:PFAD --ref object:PFAD:NAME`
- API: `POST /api/qc/check {"path": "<Ergebnis-Pfad>"}`; liest Format und Referenzen aus dem Sidecar, speichert das Ergebnis in `.review.json` unter `qc_check` (der Freigabestatus bleibt unverändert). Ohne CLIP-Modelle werden Referenzvergleiche als „nicht geprüft“ gemeldet.
- Statuswerte: `ok`, `unsicher`, `abweichung`, `nicht_geprueft`; dazu ein Gesamtwert und Korrekturvorschläge als Text.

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
- Oberfläche (Block „Qualitätsprüfung“ im Ergebnis-Dialog, Knopf, Anzeige der Vorschläge, Starten des Korrekturworkflows nach Bestätigung).
- Schwellen mit mehr Orten und echten Fehlerbildern nachschärfen; Objekt-/Kleidungsvergleich bräuchte Segmentierung (SAM3.1) statt Ausschnitten.
- Frisur und Bildkomposition.
