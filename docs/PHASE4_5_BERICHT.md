# Bericht Phasen 4 und 5: Quality Control und Produktionsintegration (2026-12-06, CachyOS)

Zur Abnahme durch den Benutzer. Grundlage: Übergabedokument Abschnitte 14, 16, 19, 21; Abgleich vorher in `docs/PHASEN_ABGLEICH.md`. Stand: 298 Unit-Tests ok, Commits 68667f7 bis 72aaf80 auf `main`.

## 1. Untersucht und geändert
**Phase 4, Quality Control** (`docs/QC_ERWEITERT.md`)
- Vorher nur die Gesichtsmetrik. Neu `qc/checks.py`: Ausgabeformat, Schärfe, Belichtung, Komposition (abgeschnittenes Gesicht), Referenzvergleich für Ort (CLIP, Urteil), Objekt und Kleidung (CLIP, nur Wert, kein Urteil), Licht und Stil (Farbwerte, grob), Korrekturvorschläge als Text.
- Zugänge: CLI `qc-check`, API `POST /api/qc/check`, Block „Qualitätsprüfung“ im Ergebnis-Dialog; Ergebnis in `.review.json` (`qc_check`), Freigabestatus unverändert.
- Korrekturlauf nach Bestätigung: `POST /api/qc/fix`, Dialog „Korrektur vorbereiten“ (Referenz wählen, Stichwort, „Weiter“, „Ja, Korrektur starten“); reiht `qwen.segment_swap` ein, es entsteht immer ein neues, ungeprüftes Bild, das Original bleibt.
- `Classifier.embed()` (CLIP-Bildvektoren) neu.

**Phase 5, Produktionsintegration** (`docs/PRODUKTION.md`, Entwurf `docs/PHASE5_ENTWURF.md`)
- `production.py`: Produktionsprojekte registrieren (`config/production_projects.json`), verbinden (nur `reference_studio/`), Trockenlauf, Kopieren freigegebener Bilder mit SHA-256, Konfliktregel, `manifest.json`, Begleitdaten ohne lokale Pfade, Referenzen, Szenenbeschreibung, Archiv-ZIP mit Liste.
- API `/api/production/*`; Oberfläche: Einstellungen, Produktion; Galerie-Dialog „Bereitstellen“ mit Vorschau; Etikett „in Produktion“; Warnung bei später abgelehnten Bildern; Block „Produktion“ im Ergebnis-Dialog.
- Entscheidungen F1 bis F7 (Benutzer: „so umsetzen“): lokal, Kopieren statt Verknüpfen, manuell, Struktur nach Übergabedokument mit Format-Unterordnern, Referenzen mit, keine ungeprüften Bilder, Archiv nur als ZIP.

## 2. Tests
| Bereich | Prüfung | Ergebnis |
|---|---|---|
| Unit | 298 Tests (davon neu: 9 QC-Prüfungen, 19 Produktion, 8 API QC/Korrektur/Produktion) | ok |
| Schärfe-Schwellen | 40 echte Bilder, künstlich verschlechtert (Weichzeichnen, Hochskalieren, JPEG) | Originale 39 von 40 „passt“; Weichzeichnen ab r=2 praktisch immer „weicht ab“; JPEG-Artefakte nicht erkannt |
| Ort-Vergleich | gleiche Szene gegen fremde Szenen | gleich 0,89 bis 0,99, fremd 0,50 bis 0,79 |
| Objekt-Vergleich | Tasse in passendem und fremden Bildern | trennt nicht (0,59 gegen 0,49 bis 0,64), deshalb nur Wert |
| Komposition | Bild mit 4 beschnittenen Varianten | 2 erkannt; 2 ohne erkanntes Gesicht („nicht beurteilt“) |
| Korrekturlauf, echt | Buch durch Tasse, ComfyUI über das Studio gestartet und beendet | 74 s, Rest des Bildes auf Sicht unverändert, Original unverändert |
| Korrekturlauf, Stichwort ohne Treffer | „book“ auf Bild mit Tasse | Tasse wurde ersetzt, **ohne Warnung** |
| Oberfläche QC | Browser-Pane, isolierte Datenkopie | Zustände passt, unsicher, weicht ab, 375 px, hell, Korrekturdialog ok |
| Oberfläche Produktion | Wegwerf-Ordner: eintragen, verbinden, Vorschau, kopieren, zweiter Lauf, nachträgliche Ablehnung, Archiv, 375 px | ok |
| Produktion, echt | `~/Produktion/static-halo-07`, 3 freigegebene Bilder, 15 Dateien | 0 Hash-Abweichungen, keine lokalen Pfade, zweiter Lauf 15 schon vorhanden |

Die Ausführung des echten Produktionslaufs ging über die Studio-API (nicht über die Oberfläche); die Oberfläche war am Wegwerf-Ordner geprüft.

## 3. Abnahmekriterien (Übergabedokument Abschnitt 21)
| Kriterium | Stand |
|---|---|
| QC: Ergebnisse mit Referenzen vergleichen | **Teilweise.** Gesicht (zuverlässig), Ort (vorläufig), Licht/Stil (grob), Objekt/Kleidung nur als Wert, Frisur nicht. |
| QC: Abweichungen werden angezeigt | **Ja** (Status je Prüfung mit Symbol und Text). |
| QC: Korrekturvorschläge können erstellt werden | **Ja**, als Text je Abweichung. |
| QC: Benutzer muss Korrekturen bestätigen | **Ja** (zwei Klicks; keine Schleife, keine Auto-Freigabe). |
| Speicherung: zentrale Studio-Verwaltung | **Ja** (bestand). |
| Speicherung: Produktionsprojekte verbinden | **Ja**, lokal getestet; Windows und NAS nicht. |
| Speicherung: beiden Speicherorten zugeordnet | **Ja** (Manifest im Projekt, `production` in der Freigabedatei, Etikett in der Galerie). |
| Speicherung: bestehende Produktionsdateien nicht überschreiben | **Ja**, im Code erzwungen und getestet (Konflikt = neuer Name). |
| Phase 5: 16:9 und 9:16 | **Ja** (Ordner `16x9`, `9x16`, sonst Verhältnis oder `sonstige`). |
| Phase 5: Export und Archivierung | **Ja**, ZIP mit Liste; ohne Löschen im Studio. |

## 4. Probleme und Grenzen
- **QC bleibt ein Hinweissystem.** Nicht erkannt: Anatomiefehler, Textreste, Rauschen, JPEG-Artefakte, Verzerrungen. Frisur und freie Komposition sind bewusst nicht umgesetzt (keine belastbare Messung). Schwellen sind vorläufig: wenig Orte, keine echten Fehlerbilder.
- **Korrekturlauf:** Das Stichwort entscheidet allein, was ersetzt wird; ein falsches Stichwort trifft ein ähnliches Objekt ohne Warnung. Nur ein Objekt, ein Szenenbild getestet, Ort und Kleidung nicht. Ausgabe 1360x768 statt Quellgröße. Keine Korrektur für Licht und Stil, Personen nur über die vorhandene Gesichts-Korrektur.
- **Produktion:** Windows-Pfade, SMB- und NAS-Ziele und das Kopieren von Videoclips im Browser sind nicht getestet. Eine kopierte, später im Studio geänderte Notiz erzeugt eine zweite Freigabedatei (Zähler), weil nie überschrieben wird. Archiv enthält keine Referenzbilder (liegen unter `references/`).
- **Selbst gefundene Fehler, behoben:** Name `state` verdeckte eine Svelte-Funktion (Seite stürzte ab); Komma am Satzende statt Punkt in einem Hinweis; Zeitstempel in der kopierten Freigabedatei erzeugte Scheinkonflikte.
- **Abweichung vom Entwurf:** Registrierung in `config/production_projects.json` statt `local.toml` (der Konfigurationseditor kennt keine Tabellen-Arrays).
- **Arbeitsweise:** Mehrfach stand in `PROJECT_STATUS.md` Veraltetes (LoRA-Verwaltung, Segment-Swap, Versionen im Protokoll); ich habe es geprüft und bereinigt. Der Statusdatei ist nicht blind zu trauen, die Berichte und Tests sind genauer.

## 5. Nötige Entscheidungen
1. **Abnahme Phase 4** trotz der genannten Lücken (Frisur, Schwellen, Objekt/Kleidung nur Wert)? Alternative: erst mehr Testmaterial mit echten Fehlerbildern und weiteren Orten.
2. **Abnahme Phase 5** nach dem lokalen Lauf, oder zuerst Windows/NAS?
3. **Umbenennung:** lokaler Ordner `~/code/no0bz-reference-studio` und Website brunzel.info bei Production Studio noch offen (nur mit Freigabe).
4. **Eingetragenes Projekt** `static-halo-07` behalten oder entfernen (nur der Eintrag, die Dateien bleiben)?

## 5a. Entscheidungen des Benutzers (2026-12-06)
1. **Phase 4:** Die Lücken (Frisur, vorläufige Schwellen, Objekt/Kleidung nur als Wert) dürfen später geschlossen werden. Ich habe das als Abnahme mit offenen Punkten verstanden; die Punkte bleiben in `docs/QC_ERWEITERT.md` und `PROJECT_STATUS.md` als offen eingetragen.
2. **Phase 5:** nur lokal abgenommen; Windows irgendwann.
3. **Umbenennung:** lokaler Ordner jetzt `~/code/no0bz-production-studio` (alter Name bleibt als Link, weil 141 Bildprotokolle absolute Altpfade enthalten; `config/local.toml` angepasst, Worktree repariert, 298 Tests und Start geprüft). Der ComfyUI-Ordner `~/no0bz-reference-studio-comfyui` ist nicht umbenannt (Installation, nur mit Freigabe). Die Website brunzel.info nennt das Projekt schon überall „no0bz Production Studio“; die übrigen Erwähnungen von „Reference Studio“ beschreiben nur die Umbenennung und blieben unverändert, es wurde nichts veröffentlicht.
4. **Projekt `static-halo-07`** bleibt eingetragen.

## 6. Nächster Schritt
Nach der Abnahme: Phase 6 (Erweiterungen) ist größtenteils umgesetzt; offen bleiben automatische Charaktererkennung über die Gesichtszuordnung hinaus, Windows-Einrichtung (Pose, `stop.ps1`, `update.ps1`) und die ccusage-Auswertung für Windows. Außerdem Verbesserungen der QC mit echten Fehlerbildern, sobald welche vorliegen.
