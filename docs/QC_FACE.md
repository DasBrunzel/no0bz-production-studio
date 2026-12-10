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
200 Ergebnisse mit Charakter-Referenz (ohne Erwachsenen-Inhalt): 156 „passt“, 37 „unsicher“, 7 „weicht ab“ (Median 0,60). Von den 7 haben 4 ein Gesicht unter 110 px (die Warnung greift), 2 liegen bei 0,32/0,34 (Pose-Transfer, LoRA-Pilot). **Schwäche gefunden:** Bei einem Charakterbogen (vier Ansichten) erkennt InsightFace den Hinterkopf der Rückansicht als größtes „Gesicht“ (Erkennungswert 0,60); die Standardauswahl „größtes Gesicht“ ergibt dann 0,03, das beste Gesicht 0,85. Schwellen bleiben unverändert (keine abgelehnten Bilder mit Gesichtsfehler vorhanden); die Gesichtsauswahl bei Bögen ist offen. Details `docs/QC_ERWEITERT.md`, Abschnitt „Messung an echten Ergebnissen“.
