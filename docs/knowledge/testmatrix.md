# Standardisierte Testmatrix

Zweck: Engines/Workflows fair vergleichen und nach Änderungen (neue Modelle, Workflows, Standardwerte) mit **denselben** Eingaben erneut messen. Die Einzeltests in `modelltests.md` haben wechselnde Prompts und 1 bis 2 Seeds und sind untereinander nicht vergleichbar.

## Aufbau (Version `core-v1`, Datei `workflows/testmatrix.json`; Erweiterung `core-v2`, Datei `workflows/testmatrix_v2.json`, siehe unten)
- **Referenzen (für alle gleich):** Jessy Fraser (erfunden), `JESSY_portrait` + `JESSY_ganzkoerper`, Rolle Charakter, Prompt über `roles.build_prompt` (kein `--realism`, keine Extras).
- **Szenen (fester Prompt für alle Workflows):** Halbtotale 3:4, Ganzkörper 3:4, Ort und Requisit (Parkbank, Buch) 16:9.
- **Seeds:** 11, 22, 33, 44. Stufe `core` = 11, 22; Stufe `full` = alle vier.
- **Workflows:** `flux2.multiref.2` (Klein 4B), `flux2_9b.multiref.2`, `qwen.multiref.2`, `h3image.multiref.2` (2 Referenzen, Standardwerte des Manifests). Nicht aufgenommen: `krea2.identity_edit.2` und `qwen21.edit_lora.2` (Austausch-/Edit-Aufgabe mit Szene als Bild 1, nicht mit denselben Eingaben vergleichbar), die Konsistenz-LoRA (getestet, im Studio nicht verwenden).
- **Metriken je Bild:** Gesichtsähnlichkeit zu `JESSY_portrait` (InsightFace, bestes Gesicht, `qc/face.py`), Gesichtsgröße in px (unter 110 px = "klein", unzuverlässig), Laufzeit laut Protokoll, Fehler. Dazu Sichtprobe am Kontaktbogen (Anatomie, Tattoos, Kleidung, Ort/Requisit), die nicht automatisiert ist.
- Ändert sich Referenz, Prompt, Seed oder Format, ist das eine **neue Version** (`name` in der Konfiguration erhöhen), sonst sind Läufe nicht vergleichbar.

## Wiederholen
```
scripts/linux/start.sh                                   # Studio
curl -X POST http://127.0.0.1:8765/api/comfy/start       # ComfyUI, Antwort abwarten
.venv/bin/python scripts/testmatrix.py run --out Bilder/Data/testmatrix_<Datum> --stage core    # oder --stage full
.venv/bin/python scripts/testmatrix.py report --out Bilder/Data/testmatrix_<Datum>
curl -X POST http://127.0.0.1:8765/api/comfy/stop        # danach Studio beenden
```
Optionen: `--workflows`, `--scenes`, `--seeds`, `--retry-errors`. Der Lauf ist fortsetzbar (fertige Zellen werden übersprungen, Fehlerzellen bleiben ohne `--retry-errors` stehen), löscht und überschreibt nichts (Bilder im Store mit neuer Version, Kontaktbögen mit Zähler) und bricht nach 3 Fehlern in Folge ab. Ausgabe: `results.json`, `report.md`, `kontaktbogen_<szene>.jpg`, `config_used.json`, Bilder in `_store/`. Unit-Tests: `tests/unit/test_testmatrix.py`.

## Ergebnis 2026-12-06 (CachyOS, RTX 3060 Ti 8 GB, ComfyUI 0.46.0, 48 Bilder, 0 Fehler, ca. 30 min GPU)
Gesichtsähnlichkeit (Mittel über 4 Seeds; in Klammern SD):

| Workflow | Halbtotale | Ganzkörper | Bank + Buch | Gesamt (n=12) | Zeit je Bild |
|---|---|---|---|---|---|
| Klein 4B | 0,70 (0,00) | 0,61 (0,03) | 0,54 (0,03) | 0,61, min 0,49 | 14 s |
| Klein 9B | 0,61 (0,03) | 0,63 (0,05) | **0,44** (0,09), min 0,38 | 0,56, min 0,38 | 38 s |
| Qwen Edit 2511 | 0,87 (0,01) | 0,78 (0,01) | 0,70 (0,01) | 0,78, min 0,69 | 55 s |
| H3 Image | 0,69 (0,04) | 0,62 (0,07), min 0,52 | 0,52 (0,02) | 0,61, min 0,50 | 45 s |

Vollständige Tabellen mit Einzelwerten je Seed: `Bilder/Data/testmatrix_2026-12-06/report.md` (nicht in Git). Kleinstes Gesicht im ganzen Lauf 112 px, also kein Wert unter der Mindestgröße.

**Sichtprobe (Kontaktbögen):** Keine Anatomiefehler (Hände, Beine, Stiefel, Bank) in allen 48 Bildern, beide Stiefel im Ganzkörper immer vorhanden, Arm-Tattoos, Halsmotte und Haare überall erkennbar, Kleidung (schwarzes Shirt, Cargohose) in allen Bildern. Qwen und Klein 4B stehen in der Halbtotale praktisch identisch frontal da wie das Referenzportrait; 9B und H3 variieren Kopf und Haltung stärker. Qwen liefert die kräftigsten, teils übersättigten Herbstfarben und glatte Haut; 9B/H3 wirken fotografischer. Bei der Bankszene sitzen 9B und H3 plausibler schräg im Bild, Qwen frontal und symmetrisch.

## Offene Schwächen und Einordnung
1. **Die Metrik belohnt Kopieren.** Qwen (0,70 bis 0,87) übernimmt Pose, Ausdruck und Kopfhaltung der Referenz; die hohe Ähnlichkeit heißt nicht, dass die Identität bei anderen Posen besser hält. Klein 4B liefert in der Halbtotale bei 4 Seeds fast dasselbe Gesicht (alle 0,70, SD 0,00), also kaum Vielfalt. Umgekehrt fällt Klein 9B bei der Bankszene auf 0,38 bis 0,42, weil der Kopf gesenkt ist (Buch lesen), obwohl die Sichtprobe dieselbe Person zeigt. Der Wert hängt am Kopfwinkel, nicht nur an der Identität.
2. **Szenen zu ähnlich in der Haltung:** Halbtotale und Ganzkörper sind frontale Standposen. Eine Szene mit gedrehtem Kopf/Profil fehlt (Referenz `JESSY_profil` ist vorhanden).
3. **Streuung:** H3 Ganzkörper 0,52 bis 0,67 und Klein 9B Bank 0,38 bis 0,57 sind die größten Spannen; sonst SD höchstens 0,05.
4. **Metrik nur gegen das Portrait.** Bei Profil-/Gesenkt-Szenen wäre der Vergleich gegen mehrere Referenzbilder (bestes) fairer.
5. Nicht gemessen: Tattoo-Treue, Kleidung und Anatomie sind nur per Sichtprobe beurteilt; keine automatische Freigabe, die Entscheidung liegt beim Benutzer.

Eindeutig behebbare Fehler wurden nicht gefunden (48/48 ohne Abbruch). Standardwerte oder Workflows wurden **nicht** geändert. **Vorschläge zur Entscheidung durch den Benutzer:** (a) `core-v2` mit zusätzlicher Szene (Kopf gedreht/Profil) und Metrik gegen alle drei Jessy-Referenzen (bestes), (b) für Szenen mit gesenktem Kopf oder Profil nicht allein nach Gesichtsähnlichkeit entscheiden, (c) die Matrix nach jeder Workflow-Änderung mit Stufe `core` (ca. 15 min) wiederholen.

## Version core-v2 (2026-12-06, auf Entscheidung des Benutzers)
- **Änderungen gegenüber v1:** zusätzliche Szene "Kopf gedreht" (`profil`, 3:4, "Medium shot from the chest up, she turns her head and looks to the left in a three-quarter side view ..."); Gesichtsmetrik = bestes Gesicht im Bild gegen das **Maximum über alle drei Jessy-Referenzen** (`JESSY_portrait`, `JESSY_ganzkoerper`, `JESSY_profil`); je Zeile zusätzlich `sim_by_ref` und `sim_ref`. Die **Modell-Referenzen bleiben Portrait + Ganzkörper**, deshalb gelten die v1-Bilder weiter; nur die 16 Bilder der neuen Szene wurden erzeugt, die 48 alten wurden ohne ComfyUI neu bewertet.
- **Wiederholen:** `scripts/testmatrix.py rescore --out <neuer Ordner> --from <alter Ordner>` übernimmt und bewertet vorhandene Zeilen neu (nur CPU), danach `run` für fehlende Zellen und `report`. Standard-Konfiguration des Skripts ist jetzt v2 (`--config workflows/testmatrix.json` für v1). Ergebnisse: `Bilder/Data/testmatrix_2026-12-06_v2/` (nicht in Git). Rund 12 min zusätzliche GPU-Zeit, 16 von 16 ohne Fehler.
- **Ergebnis v2 (Mittel über 4 Seeds):**

| Workflow | Halbtotale | Ganzkörper | Bank + Buch | Kopf gedreht | Gesamt (n=16) |
|---|---|---|---|---|---|
| Klein 4B | 0,70 | 0,61 | 0,55 | 0,53 | 0,62 (min 0,48) |
| Klein 9B | 0,61 | 0,63 | 0,46 | 0,61 | 0,59 (min 0,38) |
| Qwen Edit 2511 | 0,87 | 0,78 | 0,72 | 0,70 | 0,78 (min 0,62) |
| H3 Image | 0,69 | 0,62 | 0,53 | 0,66 | 0,63 (min 0,50) |

- **Wirkung der Mehr-Referenz-Metrik:** Sie hebt die Werte nur leicht an (Mittel über alle 16 Bilder je Workflow: 4B 0,62 gegen 0,59, 9B 0,59 gegen 0,57, Qwen 0,78 gegen 0,76, H3 0,63 gegen 0,62 mit dem Portrait allein). Das Ganzkörperbild ist bei 4B/9B/Qwen meist die beste Referenz (zusammen 30 von 48), bei H3 das Portrait (12 von 16); das Profilbild nur einmal (4B). Die Bankszene bleibt bei Klein 9B "unsicher" (0,46, min 0,38), obwohl dieselbe Person zu sehen ist: der gesenkte Kopf ist das Problem der Metrik, nicht der Identität.
- **Szene "Kopf gedreht":** alle vier Workflows setzen die gedrehte Kopfhaltung um, kein Fehler. 4B zeigt ein echtes Profil (niedrigster Wert 0,48, Brusttattoo verdeckt), 9B/Qwen/H3 Dreiviertelansicht mit sichtbarem Brusttattoo, Halsmotiv und Gesichtsschmuck; H3 zeigt zusätzlich den Nasenring der Referenz (`JESSY_profil` hat ihn). Qwen streut hier mit SD 0,06 am stärksten (0,62 bis 0,76), bei Seed 44 steht der Oberkörper anders als sonst.
- **Fazit:** v2 bestätigt die Rangfolge aus v1 (Qwen vor H3/4B/9B bei der Gesichtsähnlichkeit) und zeigt, dass sie nicht am Kopfwinkel hängt: Qwen liegt auch mit gedrehtem Kopf bei 0,70. Offen bleibt, dass die Metrik allein weder Pose-Kopieren noch Gesenkt-Fälle sauber trennt; die Sichtprobe gehört dazu. Weitere Punkte (z. B. Tattoo-Treue messen) sind nicht umgesetzt.
