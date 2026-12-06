# Tagesbericht 2026-12-06 (CachyOS, RTX 3060 Ti 8 GB)

Stand: 32 Commits, `main` gepusht, 256 Unit-Tests ok (am Morgen 204). Details je Test: `docs/knowledge/modelltests.md` (Einträge 2026-12-06), laufender Stand: `PROJECT_STATUS.md`.

## Erledigt
- **Backend-Risiken geprüft:** bis auf einen Punkt bereits behoben; neu: `/api/restart` lehnt bei laufendem Modell-Download ab (+ Test).
- **Phase 3 abgenommen** (durch den Benutzer): Oberfläche mit echtem ComfyUI geprüft (Start/Stopp, Erzeugen mit Live-Vorschau, Abbrechen, Mehrfachreferenz, Prompt-Vorschau); Engine-Durchlauf mit allen 10 Referenz-Workflows ohne Fehler (Gesichtsähnlichkeit 0,43 bis 0,62, Qwen am höchsten, Kontrolle ohne Referenz 0,18).
- **LoRA-Verwaltung** (Phase 6, Punkt 5): Inventar, Integrationsentwurf, Kandidatenliste; Katalog mit 32 LoRAs, LoRA-Slot (bis 3, mit Stärke, Preflight), Protokoll `meta["loras"]`, Auswahl auf der Seite Erzeugen, Migration der sechs Workflows mit `LORA`/`STRENGTH`. Personen-LoRAs bleiben nur über feste Workflows (Entscheidung des Benutzers).
- **Pose-Map:** DWPose-Schritt (`pose.extract.1`), Klein-Base-9B (`flux2_9b_base.pose_ref.2`, Standard 14 Schritte, ca. 190 s statt 372 s), leere Pose-Map wird abgelehnt, Verkettung in der Oberfläche (Foto als Pose-Quelle, Pose-Map wird gespeichert und im Protokoll vermerkt). Mit Freigabe installiert: Custom Node `comfyui_controlnet_aux`, Pose-Modelle (350 MB), Klein-Base-9B Q8 (10 GB).
- **Protokoll:** `meta["environment"]` (ComfyUI 0.46.0, PyTorch, Python, Custom Nodes mit Git-Commit) und `meta["model_files"]` (Größe, SHA-256, Herkunft); im Ergebnis-Dialog als eingeklappter Block „Technik“.
- **375-px-Test:** Fehler gefunden und behoben (LoRA-Liste verbreiterte die Seite auf 467 px).

## Modelltests (Kurzfassung)
| Test | Ergebnis |
|---|---|
| Klein 9B, 2 Referenzen (5 Seeds, Ganzkörper mit Schuhen) | Kein Anatomie-/Schuhfehler; Schnürung nur ungefähr; Brust-/Halstattoos schwanken; Gesicht Mittel 0,52 |
| Segment-Swap (Buch durch Tasse) | Funktioniert; Objektform nur ungefähr; Ausgabe 1360x768 statt Quellgröße |
| Klein Base, weniger Schritte (8/14/20/28) | Kein sichtbarer Unterschied; 14 Schritte als Standard gesetzt |
| Konsistenz-LoRA V2 (Szenenwechsel, Edit mit und ohne Prompt, Stärke 0/0,5/1,0, 768 und 1088) | Kein Nutzen; bei 1,0 Zoom und verändertes Gesicht; ohne LoRA besser. Im Studio nicht verwenden |
| Pose-LoRA (distilled gegen Base) | Beide folgen echten Pose-Maps; distilled 38 s, Gesicht 0,60; Base 0,52 |
| AnyLight (Qwen 2511) | Nicht getestet: braucht 3D-Rendering; zurückgestellt |

## Probleme und Grenzen
- Alle Tests mit einer Person (Jessy Fraser), meist 1 bis 2 Seeds: Eindrücke, keine Statistik.
- 5 Referenzen auf 8 GB grenzwertig; 6 bis 9 Referenzen brauchen 16 bis 24 GB und sind auf dieser Karte nicht testbar.
- Windows: Pose-Node, Modelle und Pakete fehlen dort; Benutzer hat das als nicht wichtig eingestuft.
- Neue Protokollfelder nur für neue Bilder; Dateigröße gleich heißt nicht Datei gleich (Katalog-Hash); Dateien über 3 GB ohne Katalog-Hash bleiben ohne Hash.
- Die feste Leiste „Bild erzeugen“ verdeckt auf dem Handy unten ca. 160 px des Inhalts (unverändert).
- Beim Test entstanden zwei Kopien in den Referenzordnern (`Bilder/orte/TEST_szene_buch.png`, `Bilder/requsiten/TEST_tasse_rot.png`); der Benutzer kann sie löschen.

## Entscheidungen des Benutzers heute
Phase 3 abgenommen; Personen-LoRAs nur feste Workflows; Pose-Verkettung in eigener Sitzung; Klein-Base-Standard 14 Schritte; Testbild `scene_v01.png` nicht freigegeben (Status im Studio bleibt „ungeprüft“, bis der Benutzer es per Klick ablehnt oder löscht).

## Offene Punkte
- Konsistenz-LoRA: nur noch ein Drift-Test mit mehrfach hintereinander angewendeten Edits denkbar.
- Outfit-/Objekt-Workflows, SeedVR2, Person-Swap im Engine-Durchlauf nicht gemessen (teils am 2026-12-01 per API getestet).
- Pose: Einrichtung unter Windows; Mehrpersonen- und liegende Posen nicht getestet.
- Phase 4 bis 6 laut Plan; nächster Schritt nach Entscheidung des Benutzers.

## Nächster Schritt (Vorschlag)
Nächstes Thema aus `PROJECT_STATUS.md` wählen (z. B. Phase 4 Quality Control oder Produktionsintegration); jeweils eigene Sitzung.
