# Quality Control: Gesichtsmetrik (Phase 4, erster Baustein)

## Verfahren
- ArcFace-Embeddings aus InsightFace `buffalo_l` (Erkennung + Erkennungsmodell, CPU reicht), Kosinus-Aehnlichkeit.
- Modul `src/no0bz_production_studio/qc/face.py`, CLI: `python -m no0bz_production_studio.cli qc-face BILD --ref REF [--ref ...] [--any-face]`.
- Abhaengigkeiten optional (`requirements-qc.txt`, Projekt-`.venv` mit Python 3.11; `scripts/linux/setup.sh` bevorzugt jetzt 3.11-3.13). Modelle (ca. 280 MB) lädt InsightFace nach `~/.insightface`; Lizenz des Modellpakets: nur nicht-kommerzielle Nutzung, fuer das private Projekt ok.
- Ergebnis ist ein **Hinweis**, keine automatische Freigabe oder Ablehnung (Freigabe nur durch den Benutzer).

## Kalibrierung (2026-11-29, `reports/qc_face_calibration.json`)
| Vergleich | Aehnlichkeit |
|---|---|
| gleiche Figur, zwei freigegebene Bilder (Kade-Portrait vs. -Ganzkoerper) | 0,89 |
| freigegebene Kade-Bilder vs. reale Fotos Ref1/Ref2 | 0,47-0,54 (KI-Figur weicht bewusst etwas von den realen Fotos ab) |
| Ref1 vs. Ref2 (beide real) | 0,52 |
| andere Personen (Jessy, Rei) vs. Kade | -0,01 bis 0,14 |
| Testbilder, die klar nach Kade aussehen, vs. freigegebenes Portrait | 0,5-0,88 (Qwen 1 Ref 0,88; 9B-Kostuem 0,86; Qwen 2-3 Refs 0,53-0,77; 9B 0,42-0,65) |
| schwache Faelle | FLUX 4B mit 3 Refs 0,31; Weitwinkel/kleine Gesichter 0,09-0,38 |

**Schwellen** (gegen freigegebene Referenzen): >= 0,50 "passt", 0,35-0,50 "unsicher", < 0,35 "weicht ab". **Grenzen:** Sonnenbrille und kleine Gesichter senken die Werte; unter ca. 110 px Gesichtsgroesse warnt das Werkzeug ("Vergleich unzuverlaessig"). Bei Szenen mit mehreren Personen `--any-face` verwenden (bestes Gesicht) und visuell gegenpruefen. Genaue Schwellen sollten mit mehr Material nachgeschaerft werden.

## Frage: Helfen Ref1/Ref2 (reale Fotos) bei Kade-Bildern?
Test mit je 4 Seeds (9B, 9:16, gleicher Prompt): 2 Referenzen (Portrait + Ganzkoerper) vs. 4 Referenzen (+ Ref1 + Ref2).

| | zu freigegebenem Portrait | zu Ref1 (real) | zu Ref2 (real) |
|---|---|---|---|
| 2 Referenzen | **0,68** (0,66-0,74) | 0,47 | 0,42 |
| 4 Referenzen | 0,60 (0,43-0,67) | **0,55** | 0,48 |

Ergebnis: Ref1/Ref2 ziehen das Gesicht messbar Richtung reale Fotos (+0,08/+0,06), entfernen es aber vom freigegebenen KI-Kade (-0,08) und machen die Ergebnisse unruhiger (ein Seed kippte stark zu Ref1). Ref1 uebertraegt zudem Licht/Hintergrund (Tageslicht-Selfie). **Empfehlung:** fuer Konsistenz mit den freigegebenen Kade-Bildern ohne Ref1/Ref2 arbeiten; sie nur zusaetzlich verwenden, wenn das Gesicht naeher an der realen Person liegen soll. **Entscheidung des Benutzers (2026-11-29): Ref1/Ref2 werden bei Kade weggelassen.** Kade-Bilder nutzen nur die freigegebenen Bilder aus `04_Charaktere/Kade-Vance/` (Portrait, Ganzkoerper u. a.). Das weicht bewusst von der Gemini-Planung ab, die Ref1/Ref2 bei jedem Kade-Bild hochlaedt.

## Messung an echten Ergebnissen (2026-12-10)
200 Ergebnisse mit Charakter-Referenz (ohne Erwachsenen-Inhalt): 156 „passt“, 37 „unsicher“, 7 „weicht ab“ (Median 0,60). Von den 7 haben 4 ein Gesicht unter 110 px (die Warnung greift), 2 liegen bei 0,32/0,34 (Pose-Transfer, LoRA-Pilot). **Schwäche gefunden:** Bei einem Charakterbogen (vier Ansichten) erkennt InsightFace den Hinterkopf der Rückansicht als größtes „Gesicht“ (Erkennungswert 0,60); die Standardauswahl „größtes Gesicht“ ergibt dann 0,03, das beste Gesicht 0,85. Schwellen bleiben unverändert (keine abgelehnten Bilder mit Gesichtsfehler vorhanden); die Gesichtsauswahl bei Bögen wurde danach geändert (siehe nächster Abschnitt). Details `docs/QC_ERWEITERT.md`, Abschnitt „Messung an echten Ergebnissen“.

## Gesichtswahl (geändert 2026-12-10)
**Problem:** `compare()` nahm das flächengrößte erkannte Gesicht. Beim Charakterbogen `sheet_v02` (vier Ansichten) war das der Hinterkopf der Rückansicht (Erkennungswert 0,60, 329 px) → Ähnlichkeit 0,03 („weicht ab“), obwohl die Vorderansicht 0,85 hat.

**Untersucht (nur lesend, InsightFace auf der CPU, 200 Ergebnisse mit Charakter-Referenz plus 111 Ergebnisse mit Gesicht ohne Charakter-Referenz als „fremde“ Gegenprobe):**
- Nur 7 der 200 Bilder haben mehr als ein Gesicht: 6 Bögen (4 Ansichten bzw. 4 Close-ups) und 1 Video-Referenzbogen. Echte Szenen mit mehreren Personen und Charakter-Referenz gibt es im Bestand nicht.
- Erkennungswert des größten Gesichts: kleinster echter Wert 0,67, Median 0,89; der Hinterkopf liegt mit 0,60 als einziger darunter. In den Bögen haben aber auch Profil-/Rückansichten 0,67–0,80 – ein Erkennungswert allein trennt Ansichten nicht sicher.
- Gegenprobe fremde Personen (111 Bilder, 12 mit mehreren Gesichtern) gegen die Referenzen: größtes Gesicht, größtes mit Erkennungswert ≥ 0,65 und „bestes Gesicht“ ergeben dieselben Urteile (1 passt, 6 unsicher, 104 weicht ab; die höheren Werte stammen von Bildern, die selbst aus Bögen der Figur entstanden). Der Bestand zeigt also keinen Fall, in dem „bestes Gesicht“ eine fremde Person durchlässt – aber nur, weil es keine passende Szene gibt.
- Grundsätzliches Risiko von „bestes Gesicht“ (höchste Ähnlichkeit): In einer Szene, in der die Hauptperson die falsche ist und die Referenzperson klein im Hintergrund steht, würde es „passt“ melden. Deshalb nicht als Standard.

**Entscheidung:**
1. **Standard:** das größte Gesicht mit Erkennungswert ≥ 0,65 (`MIN_DET_SCORE`); erreicht keines den Wert, das größte überhaupt. Das schließt unsichere Erkennungen wie Hinterköpfe aus, ändert sonst nichts (in den 200 Bildern betrifft es nur den einen Bogen) und hält die Hauptperson im Blick: eine fremde Hauptperson bleibt „weicht ab“.
2. **Bögen:** Workflows mit der Manifest-Eigenschaft `faces_same_person: true` (`h3.charsheet.1`, `h3.charsheet_closeups.2`) vergleichen das Gesicht mit der höchsten mittleren Ähnlichkeit zu allen Referenzen. Dort zeigen alle Gesichter dieselbe Person, das Risiko aus Szenen besteht nicht. Das deckt auch Bögen ab, deren größte schwache Ansicht einen hohen Erkennungswert hat. Keine Namensliste im Code; Aufrufer (`POST /api/qc`, `scripts/qc_eval_real.py`) lesen die Eigenschaft über `WorkflowRegistry.spec_for(meta)`.
3. Der Haken „bestes Gesicht“ in der Oberfläche (`any_face`) bleibt wie bisher (je Referenz das beste Gesicht, für Szenen nach eigener Sichtprüfung).

Das Ergebnis enthält jetzt `face_index`, `face_px`, `face_det` und `face_rule` (`groesstes` | `bestes` | `jedes`); `largest_face_px` bleibt das größte Gesicht (Anzeige), die Warnung unter 110 px bezieht sich auf das verglichene Gesicht. Unit-Tests: `tests/unit/test_qc_face_pick.py` (Hinterkopf-Fall, Bogen mit sicher erkannter Rückansicht, Szene mit fremder Hauptperson, Rückfall ohne sichere Erkennung, Mittel über mehrere Referenzen).

**Nachmessung (`--neu`, 2026-12-10):** 200 Ergebnisse mit Gesichtswert. Vorher 156 passt, 37 unsicher, 7 weicht ab (Median 0,6045); nachher **157 passt, 37 unsicher, 6 weicht ab** (Median 0,605). Einzige Änderung: `sheet_v02` 0,03 → 0,85 (Regel „bestes“); die übrigen 5 Bögen hatten schon vorher das beste Gesicht als größtes. Alle 194 anderen Werte sind gleich.

