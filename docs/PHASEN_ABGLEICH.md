# Abgleich Phasen 4 bis 6 mit dem Übergabedokument (2026-12-06, CachyOS)

**Nachtrag 2026-12-06:** QC um Format, Schärfe, Belichtung und Referenzvergleiche (Ort, Objekt/Kleidung nur Wert, Licht/Stil) erweitert, Backend und CLI/API, noch ohne Oberfläche; Details und Grenzen `docs/QC_ERWEITERT.md`. Die Tabelle unten zeigt den Stand vor dieser Erweiterung. Phase 5 danach umgesetzt (Registrierung, Vorschau, Kopieren mit Hash und Manifest, Archiv, Etikett in der Galerie; `docs/PRODUKTION.md`), noch nicht an einem echten Projekt. Danach abgerundet: Komposition (abgeschnittenes Gesicht), Korrekturlauf per Segment-Swap nach Bestätigung (echt getestet für ein Objekt); Frisur bewusst nicht umgesetzt.

Grundlage: Übergabedokument Abschnitte 14, 16, 19 und 21. Methode: Statusdatei, `docs/UI.md`, `docs/QC_FACE.md` und Stichproben im Code (`qc/face.py`, `ui/app.py`, `modules/`); **keine vollständige Code-Prüfung, nichts ausgeführt**. Einträge „fehlt“ heißen: nicht gefunden.

## Phase 4 – Quality Control
| Ziel | Stand |
|---|---|
| Referenzvergleiche | **Teilweise.** Nur Gesicht/Charakteridentität (InsightFace, Ampel). Frisur, Kleidung, Location, Objekte, Komposition, Bildfehler, Ausgabeformat: fehlt (7 von 9 Prüfbereichen aus Abschnitt 14). |
| Abweichungserkennung | **Teilweise.** Nur Gesicht (Messwert, Ampel, Hinweis unter 110 px). |
| Korrekturvorschläge | **Teilweise.** Hinweis im Gesichts-Dialog; kein „QUALITY CHECK“-Bericht je Referenz mit konkretem Vorschlag (z. B. Location per Inpainting). |
| manuelle Freigabe | **Erfüllt** (nur per Klick). |
| gezielte Korrekturworkflows | **Teilweise.** Gesichts-Korrektur (Klein 9B). `qwen.segment_swap` existiert, ist aber nicht mit der QC verbunden. |
| Versionsvergleich | **Erfüllt** (A/B-Vergleich, Vergleich mit Original bei Gesichts-Korrektur). |

## Phase 5 – Produktionsintegration
| Ziel | Stand |
|---|---|
| Verbindung mit Produktionsprojekten | **Fehlt.** Kein Registrieren eines Produktionsprojekts als Zielordner gefunden. |
| zentrale Referenzverwaltung | **Erfüllt** (Kartei, Referenzen, Karten). |
| Synchronisation (Prüfsummen, Zuordnung zu beiden Speicherorten) | **Fehlt.** Es gibt nur Export freigegebener Bilder nach `<Ergebnisordner>/_export/`. |
| Freigabeordner | **Teilweise.** Freigabe als Status in `.review.json`, kein eigener `approved/`-Ordner. |
| 16:9 und 9:16 | **Erfüllt.** |
| Export und Archivierung | **Teilweise.** Export ja, Archivierung nicht gefunden. |

## Phase 6 – Erweiterungen
Umgesetzt: Charakter-LoRAs (nur feste Workflows, Entscheidung des Benutzers), Gesichtseinbettungen und Ähnlichkeitsprüfung, zusätzliche Bildmodelle, Maskierung (SAM3.1, Segment-Swap), Batch (Warteschlange, mehrere Seeds), Szenenvarianten („Mehr davon“), Module Character, Orte, Requisiten, Video. Offen: automatische Charaktererkennung über die Gesichtszuordnung hinaus, keine Prüfung gemacht.

## Abnahmekriterien Abschnitt 21 (Speicherung)
- Zentrale Studio-Verwaltung: erfüllt.
- **Produktionsprojekte verbinden: nicht erfüllt.**
- **Zuordnung zu beiden Speicherorten: nicht erfüllt.**
- Keine Überschreibung von Produktionsdateien: im Export und Papierkorb abgesichert, mangels Projektanbindung nicht im Sinne des Kriteriums prüfbar.
- Quality Control: „Ergebnisse mit Referenzen vergleichen“ und „Korrekturvorschläge“ nur für Gesichter.

## Folgerung
Die größte Lücke ist **Phase 5** (Produktionsprojekt als Zielordner, Synchronisation mit Prüfsummen), danach die Erweiterung der **QC** über das Gesicht hinaus. Beides braucht Entscheidungen des Benutzers (Zielordner, Struktur, welche QC-Bereiche zuerst).
