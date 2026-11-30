# PROJECT_STATUS

Zuletzt aktualisiert: 2026-11-30 (CachyOS, Phase 3 mit neuer Oberflaeche, Benutzer testet; Abnahme steht aus)

## Aktueller Stand
Phase 1 (Systemanalyse) und Phase 2 (Multi-Reference Engine) sind abgeschlossen. Vorhanden: Paket `src/no0bz_studio` (Client, Manifest, Rollen, Formate, Ergebnisablage, CLI, 27 Unit-Tests), Engines Qwen-Image-Edit-2511, FLUX.2 Klein 4B/9B, MiniMax H3 Image, SAM3.1, Gesichtsmetrik (InsightFace) und eine Wissensbasis mit 39 Modelltests. **Phase 3 (Oberflaeche) ist vom Benutzer freigegeben (2026-11-30) und startet in einem neuen Chat; zuerst UI-Plan zeigen.** Statusberichte der Chats: `docs/status/`.

## Phase 3 (CachyOS, 2026-11-30)
**Implementiert:** lokale Oberflaeche (`src/no0bz_studio/ui/`, Doku `docs/UI.md`): Erzeugen, Galerie/Freigabe, Referenzen, System. 38 Unit-Tests ok; Galerie, Detail, Freigabe (nur `.review.json`), Gesichtsmetrik und Prompt-Vorschau im Browser mit echten Testbildern geprueft. **Integrationstest (2026-11-30):** Erzeugungslauf ueber die UI mit Qwen, 1 Referenz, 9:16, Kade-Modus: ok, 70 s (`docs/knowledge/modelltests.md`). Phase 3 gilt nach Benutzer-Abnahme als abgeschlossen; weitere Engines (9B, H3, Mehrfachreferenzen) ueber die UI nicht einzeln getestet. **Danach ergaenzt (2026-11-30):** Referenz-Upload, Kartei mit Charakterkarten (Erstellungsinfos, Hauptbild), Verwalten (umbenennen/verschieben/Papierkorb), Kategorie = Ablageordner (Aenderung verschiebt), Gruppen/Unterkategorien (z. B. Instrumente), "Als Referenz ablegen"; 51 Tests. **Offen in Phase 3:** Abnahme durch den Benutzer, Engines 9B/H3/Mehrfachreferenzen und Outfit-/Objekt-Workflows ueber die UI nicht einzeln getestet, kein Abbrechen laufender Auftraege, kein Fortschrittsbalken, Windows-Start nicht getestet. Start: `scripts/linux/start.sh` (Pakete: `requirements-ui.txt`). Config: `reference_dirs`, `kade_dirs`, `[ui] port` in `config/local.toml`.

**Neue Oberflaeche (2026-11-30):** Design- und Technikplan vom Benutzer freigegeben und umgesetzt, fertiges Design vom Benutzer bestaetigt (funktionale Abnahme von Phase 3 steht noch aus): Svelte 5 + Vite, Quellcode `src/no0bz_studio/ui/frontend/`, gebautes Ergebnis mitversioniert in `ui/static/` (Start weiter ohne Node), Build mit `scripts/linux/build_ui.sh` / `scripts/windows/build_ui.ps1`, Doku und API-Wuensche in `docs/UI.md`. Backend und API unveraendert, 51 Tests gruen. Mit kopierten Daten und simuliertem ComfyUI im Browser geprueft: Seiten, Detailansichten und Dialoge, Schreibfunktionen (Freigabe und Zurueck auf ungeprueft, Karte, Bildinfos, Hauptbild, Umbenennen, Verschieben, Papierkorb, Kategorie, Gruppen, Upload, Als Referenz ablegen), Auftrag mit 2 Bildern, Kade-Modus, nicht erreichbarer Server. Breiten 1440, 900 und 375 px sowie helle Darstellung stichprobenartig; danach Galerie und System am echten Server nur lesend. **Nicht geprueft:** echte Erzeugung ueber die neue Oberflaeche, echte Gesichtsmessung (nur Anzeige gespeicherter Beispielwerte), Upload durch echtes Ziehen mit der Maus, andere Browser, Windows (Start und `build_ui.ps1`).

**Paket A+B, Frontend (2026-11-30):** umgesetzt (Einstellungen, ComfyUI-Steuerung mit Konsole, Fortschritt mit Live-Vorschau, Aufloesungswahl, einklappbare Prompt-Vorschau, Kade-Modus aus der Oberflaeche entfernt). Im Browser mit simulierten Endpunkten geprueft, auch mit dem alten Backend und bei 375 px Breite; Formate, Vorschau, Einstellungen und ComfyUI-Status zusaetzlich mit einer isolierten Kopie des Backend-Entwicklungsstands. **Nicht geprueft:** echtes Starten/Beenden von ComfyUI, echte Konsolenausgabe und echte Live-Vorschau. **Danach am echten Server (Backend f0784e9) ohne Schreibzugriffe geprueft:** alle 36 im Normalmodus erlaubten Format-/Groessenkombinationen (Vorschau = Anzeige), Einstellungen, ComfyUI gestoppt, echte Konsolenausgabe (122 Zeilen, ANSI-Farben, Warnungen), Kartei; System und Kartei auch hell. Start/Stopp und Live-Vorschau wurden von dieser Sitzung nicht ausgeloest. **Offen (Entscheidung Benutzer):** Seit dem Wegfall von `kade_dirs` fehlt die Karte "Kade Vance", weil die 5 Bilder in `ref/Kade-Vance/Kade-Vance/` eine Ebene zu tief liegen. Sie sind vorhanden und unter Referenzen nutzbar; verschoben wurde nichts.

**Paket C, Warteschlange, Frontend (2026-11-30):** umgesetzt und im Browser mit einer isolierten Kopie des echten Warteschlangen-Backends (dca4f8c) und simuliertem ComfyUI geprueft: Anlegen, automatischer Start des naechsten Auftrags, Fehler, Reihenfolge, Entfernen, Leeren, Pause und Fortsetzen, Abbruch mitten in einer Serie, volle Liste (20), 375 px Breite. **Nicht geprueft:** Abbruch mit echtem ComfyUI. **Offenes Risiko (Backend):** Faellt ComfyUI aus, schlagen alle wartenden Auftraege nacheinander fehl; die Liste sollte dann automatisch pausieren. Weitere Wuensche: `docs/UI.md`.

**Paket G, Kategorien und Bilderkennung, Frontend (2026-11-30):** umgesetzt und im Browser mit einer isolierten Backend-Kopie (738828e) und Datenkopien geprueft: Kartei, Ablegen, Erkennung von 34 Bildern mit dem echten CLIP-Modell (Ergebnis in `docs/knowledge/modelltests.md`), Uebernehmen von Gruppe und Kategorie. Einrichtung mit simuliertem Download geprueft, auch Fehler und zweiter Versuch; Erkennungsdialog und Kartei zusaetzlich bei 375 px. **Nicht geprueft:** echter Download, fehlende Pakete, abgelehntes Verschieben (Konflikt) im Dialog. Die 5 Kade-Bilder sind jetzt in der Kartei unter "Bilder ohne Karte" sichtbar, verschoben wurde nichts (Entscheidung Benutzer offen). **Offenes Risiko (Backend):** InsightFace kann auf einem neuen Rechner beim Erkennen ungefragt Modelle herunterladen.

## Wuensche des Benutzers vom 2026-11-30 (Stand der Umsetzung)
Backend fertig und getestet (79 Tests): Aufloesung (9 Formate, SD-UHD, frei), Experten-Modus + VRAM-Erkennung, Workflows nach VRAM (neu, ungetestet: flux2.multiref.4, h3image.multiref.5-8), ComfyUI Start/Stop/Konsole, Live-Fortschritt mit Vorschau, Warteschlange + Abbrechen, Bilderkennung (CLIP, Vorschlaege), Ablage mit Name/Kategorie/Gruppe, Gesichter benennen/pruefen, Uebersetzer (Opus-MT) + Prompt-Assistent (+ optional Ollama), Konfiguration/Neustart/Modellpruefung, Export. Kade-Modus entfernt. CUDA-13-Test: kleiner Gewinn, Produktiv-venv unveraendert (`docs/knowledge/modelltests.md`).
**Frontend** dieser Punkte baut die Opus-Session (Svelte). **Noch offen:** Gesichts-Korrektur (Workflow mit Maske, noch nicht gebaut), Modell-Downloads ueber die Oberflaeche (Katalog), reale Tests der neuen Workflows (h3 5-8 brauchen groessere GPU), Pruefung des Prompt-Assistenten mit Ollama, Website-Anpassung.

**Pakete D und E, Frontend (2026-11-30):** umgesetzt und mit isolierter Backend-Kopie (d3cb02c), Datenkopien, echtem Opus-MT und InsightFace sowie simuliertem Ollama im Browser geprueft: Uebersetzen, Verbessern, Uebernehmen, Rueckgaengig, fehlender Uebersetzer, Ollama-Einstellungen, Gesichter markieren, vergleichen und erneut oeffnen (Rahmen deckungsgleich, auch in Originalgroesse); bei 375 px Vorschlag, Ansicht mit Rahmen und Einstellungen. **Nicht geprueft:** echtes Ollama, Uebersetzer-Download, Bilder ohne oder mit kleinen Gesichtern, fehlende InsightFace-Modelle. "Verbessern" von Gesichtern folgt spaeter, es gibt dafuer keinen Platzhalter. **Dringend (Backend):** Die Ollama-Adresspruefung laesst fremde Hosts zu (im Test bestaetigt). Bis zur Korrektur Ollama nur ueber die Oberflaeche einstellen, nicht ueber Datei oder API. Details: `docs/UI.md`, Wuensche.

**Pfade und Ports, Workflow-Sperren, Export, A/B-Vergleich, Frontend (2026-11-30):** umgesetzt und im Browser mit einer vollstaendig isolierten Studio-Kopie (Backend 57d6994, eigene `local.toml`, Datenkopien, simuliertes ComfyUI) geprueft, einschliesslich echtem Neustart dieser Kopie mit Portwechsel und wartendem Auftrag; Pfade, Vergleich und Galerie auch bei 375 px. Die echte `local.toml` blieb unveraendert (Pruefsumme). **Nicht geprueft:** Neustart am echten Studio und unter Windows, Modellpruefung mit echtem ComfyUI, gesperrte Workflows im Experten-Modus, fehlgeschlagener Neustart. **Entschieden:** Tasten A/R/U fuer Freigeben, Ablehnen und Zuruecksetzen werden nicht eingebaut (siehe Entscheidungen). **Offen (Backend):** Workflow-Sperre wird dort nicht durchgesetzt; weitere Punkte in `docs/UI.md`, Wuensche.

**Papierkorb, Aufraeumen, neue Karten, Frontend (2026-11-30, bfada52):** umgesetzt und im Browser mit einer vollstaendig isolierten Studio-Kopie (Backend 76b5244, Start bricht bei Ordnern ausserhalb der Kopie ab) geprueft: neue und doppelte Karte, Upload und Erzeugen aus der Karte (Projekt vorbelegt, ohne echten Auftrag), Vorschlag beim Ablegen (auch mehrdeutig), Papierkorb fuer markierte Bilder, "Alles loeschen" mit falschen Eingaben, zwischenzeitlicher Aenderung und wartendem Auftrag, endgueltiges Leeren (164 Dateien der Kopie; Galerie und fremde Datei blieben). Erste Stufe von "Alles loeschen" auch bei 375 px. Alle 157 echten Dateien unter `Bilder/` und `config/local.toml` per Pruefsumme unveraendert. **Nicht geprueft:** Aufraeumen unter Windows, Abbruch mitten in einer Loeschaktion, mehr als 500 markierte Bilder, InsightFace-Download. **Dringend (Backend):** Im Papierkorb koennen Begleitdateien gleichnamiger Bilder ueberschrieben werden (bestaetigt). Bis zur Korrektur Bilder mit gleichem Namen und verschiedener Endung (z. B. `a.png` und `a.jpg`) nicht nacheinander in denselben Papierkorb legen. Details: `docs/UI.md`, Wuensche.

**Karten loeschen, Sprungmarken, Versionshinweis, Frontend (2026-11-30):** umgesetzt und im Browser mit einer vollstaendig isolierten Studio-Kopie (Backend 43ac4c0) geprueft: Direktlink zum Aufraeumen beim ersten Laden (Desktop und 375 px), Springen mit ungespeicherten Eingaben; Karte mit Unterordner und fremder Datei, Karte ohne Bilder, 3 und 4 Karten, falsche Eingabe, zwischenzeitliche Umbenennung (nichts verschoben); Rueckfrage fuer einen Modellordner (abgebrochen); Einzelbild in Galerie und Referenzen, Bild im Modellordner und lose im Referenzordner; Versionshinweis und Neuladen. 157 echte Dateien unter `Bilder/` und `config/local.toml` per Pruefsumme unveraendert. Die vorhandenen Papierkorb-Ordner unter `Bilder/Data` und `Bilder/ref` stammen nicht aus diesen Tests. **Nicht geprueft:** Teilfehler beim Loeschen mehrerer Karten, der neue Hinweistext bei zwischenzeitlich umbenannten Karten, tatsaechliches Loeschen eines Modellordners als Karte, Windows. Der Cache-Header fuer `index.html` ist im Backend erledigt (81c1bb3). **Offen (Backend):** Schluessel `_papierkorb` (500). Details: `docs/UI.md`, Wuensche.

## Vorhandene Dateien
- Übergabedokumente (Kopie vom NAS): `no0bz_Reference_Studio_Übergabedokument.md`, `no0bz_Reference_Studio_Autonomous_Development.md`
- `README.md`, `CLAUDE.md`, `PROJECT_STATUS.md`, `CHANGELOG.md`, `WEBSITE-LOG.md`
- `.gitattributes`, `.gitignore`, `config/local.example.toml`
- `scripts/linux/*.sh`, `scripts/windows/*.ps1` (diagnose, setup funktional; start/stop/update Platzhalter, Exit-Code 2)
- `docs/WINDOWS_FIRST_START.md`, `docs/SYSTEM_CACHYOS.md`, `docs/WEBSITE_LOG_FORMAT.md`
- Ordner mit `.gitkeep`: `src/ tests/ workflows/ reports/ccusage/{cachyos,windows11}/ website-assets/`

## Erledigt
- System erfasst (siehe `docs/SYSTEM_CACHYOS.md`)
- Lokales Repo `~/code/no0bz-reference-studio`, Branch `main`, lokale Git-Konfiguration ohne Zeilenenden-Konvertierung
- Linux-Diagnose getestet (läuft)
- Windows 11 (2026-11-29): Klon unter `D:\no0bz-reference-studio\code\no0bz-reference-studio`, `git pull --ff-only` ok, `setup.ps1` und `diagnose.ps1` getestet (laufen); Skripte gehärtet, Exit-Codes korrekt
- Windows-Systemdaten und ComfyUI-Bestandsaufnahme (nur lesend) in `docs/SYSTEM_WINDOWS11.md`
- Windows: ComfyUI 0.46.0 neu installiert unter `D:\no0bz-reference-studio\ComfyUI` (Freigabe des Benutzers), eigene venv (Python 3.12.10, PyTorch 2.11.0+cu128, CUDA ok). API-Test erfolgreich. NAS-Modelle per `extra_model_paths.yaml` eingebunden (nur lesend, keine Downloads); FLUX.2-Klein-4B- und Qwen-Image-Edit-2511-Dateien vorhanden. Custom Node ComfyUI-GGUF installiert (Loader-Nodes sichtbar, Qwen-GGUF wird gefunden).
- CachyOS (2026-11-29): Frische ComfyUI 0.46.0 unter `~/no0bz-reference-studio-comfyui/ComfyUI` (Python 3.11.18-venv, PyTorch 2.11.0+cu128, CUDA ok). Modelle aus `~/ComfyUI_MiniMaxH3/ComfyUI/models/` per `extra_model_paths.yaml` eingebunden (nichts kopiert, NAS nicht nötig). ComfyUI-GGUF installiert; FLUX.2-Klein- und Qwen-GGUF-Dateien sichtbar. API-Test ok. Bestehende ComfyUI und Conda-Umgebungen unverändert.
- Phase 1 (CachyOS, 2026-11-29): Berichte in `reports/` (system_audit, comfyui_inventory, model_inventory), `docs/architecture.md`, Testworkflows FLUX.2/Qwen erfolgreich, ccusage gespeichert. Freigabe fuer Phase 2 erteilt.
- Phase 2 (CachyOS, 2026-11-29): Paket `src/no0bz_studio/` (Client, Manifest, Rollen, Formate, Ergebnisse, Engine, CLI), 11 Workflows, 21 Unit-Tests + Integrationslaeufe bestanden. Refinement-Workflow ergaenzt (`flux2.refine`), alle 11 Workflows real getestet, 21 Unit-Tests: **Phase 2 abgeschlossen**. Realismus-Verbesserung: Engine `flux2_9b` (Klein 9B, nicht-kommerziell) + `--realism`, siehe `reports/system_audit.md`. Phase-4-Vorarbeit: Gesichtsmetrik (`docs/QC_FACE.md`). Naechster Schritt: Phase 3 (Oberflaeche), vorher Freigabe. Bericht: `docs/PHASE2_BERICHT.md`.

## Offen
- Phase 1–6 gemäß Übergabedokument
- Umbenennung in **no0bz Production Studio** (Dach mit Modulen Reference, Character, spaeter Video): in Texten, Oberflaeche und Doku umgesetzt (2026-11-30, freigegeben). **Umgesetzt 2026-11-30:** GitHub-Repository `no0bz-production-studio`, Python-Paket `no0bz_production_studio`. **Noch offen (nur nach Freigabe):** lokaler Ordner `~/code/no0bz-reference-studio` (Config-Pfade, Sitzungsverlauf), Website brunzel.info (Projektseite, Tagebuch; eigenes Repo)
- Phase 3 bis 6
- Offene Schwaechen: Text auf Requisiten, Beschriftungsreste, H3 Image mit 5 Referenzen auf 8 GB, Qwen vermischt Figuren ab 3 Referenzen
- ccusage-Auswertung Windows 11 (CachyOS erledigt: `reports/ccusage/cachyos/`)

## Bekannte Probleme
- Windows: Alter Gerüst-Ordner `E:\ComfyUI-Easy-Install` bleibt unverändert und ungenutzt.
- Windows: Laufwerk C: nur ca. 19 GB frei – große Installationen/Modelle nicht auf C:.
- Windows: Standard-Python ist 3.14; die vorhandene `.venv` nutzt 3.14.3 (3.12 wäre mit `setup.ps1 -PythonVersion 3.12` möglich).
- Git-Identität war global nicht gesetzt; lokal im Repo Platzhalter `no0bz` / `no0bz@users.noreply.github.com` gesetzt (anpassbar, siehe unten).
- Das Standard-`python3` im PATH gehört zu Anaconda; `setup.sh` nutzt bewusst `/usr/bin/python3`.

## Entscheidungen (Benutzer)
- 2026-11-30: **Freigeben, Ablehnen und Zuruecksetzen nur per Klick, keine Tastenkuerzel dafuer** (A/R/U ausdruecklich abgelehnt). Blaettern, Originalgroesse, Schliessen und Hilfe duerfen Tasten haben.
- 2026-11-29: Kade-Bilder **ohne** Ref1/Ref2 (reale Fotos); nur freigegebene Kade-Bilder als Referenz (Begruendung und Messwerte: `docs/QC_FACE.md`).
- 2026-11-29: Klein 9B und Civitai-LoRAs nur privat/nicht-kommerziell nutzen.
- 2026-11-29: **Kein LoRA-Training.** Stattdessen sehr gute Referenz- und Startbilder erzeugen (Entscheidung des Benutzers).

- 2026-11-30: Umbenennung auf **no0bz Production Studio** freigegeben; dieses Repo ist das Modul **Reference Studio**. Repo und Paket am selben Tag ebenfalls umbenannt (auf Wunsch des Benutzers).
- 2026-11-29: Projektname **no0bz Production Studio**; NSFW lokal nur mit erwachsenen Charakteren; Videoeditor erst in weiter Zukunft; Wissen bleibt als Markdown im Repo.

## Wissensbasis
- Alle Modell-/LoRA-/Workflow-Tests stehen in `docs/knowledge/modelltests.md` (nachgetragen 2026-11-29, ab jetzt sofort nach jedem Test), Ideen/Recherchen in `docs/IDEEN_SAMMLUNG.md`.

## Erforderliche Benutzerfreigaben
1. (Erledigt 2026-11-29) Custom Node ComfyUI-GGUF freigegeben und installiert
4. Optional: echte Git-Identität (Name/E-Mail bzw. GitHub-noreply-Adresse)
5. Vor Phase 1 laut Übergabedokument: Freigabe nach dem Analysebericht, bevor etwas installiert/verändert wird

## GitHub-Synchronisation
**Eingerichtet.** Privates Repo `DasBrunzel/no0bz-production-studio` (https://github.com/DasBrunzel/no0bz-production-studio; bis 2026-11-30 `no0bz-reference-studio`, GitHub leitet alte Adresse weiter), Remote `origin` auf CachyOS umgestellt, `main` gepusht. **Windows-Klon:** `git remote set-url origin https://github.com/DasBrunzel/no0bz-production-studio.git`, danach `git pull --ff-only`; Paket heisst jetzt `no0bz_production_studio`.

## Nächste Schritte
0. Phase 3 abschliessen: `reference_dirs`/`kade_dirs` in `config/local.toml` eintragen, Benutzer-Abnahme der UI.
1. (Erledigt 2026-11-29) Projektseite, Blogbeitrag, Tagebuch und Testarchiv auf brunzel.info veroeffentlicht (Commit f67b453 im Website-Repo). Online-Pruefung steht noch aus.
2. Phase 3 (Oberflaeche) freigegeben (2026-11-30), Start in neuem Chat: zuerst UI-Plan (Technik, Seiten, Ablauf) zeigen. Rahmen: lokal, Freigabe jedes Bildes durch den Benutzer (keine Auto-Freigabe), Formate 16:9/9:16, Anzeige der Gesichtsmetrik, Referenzrollen waehlbar. Umbenennung noch offen
3. Standardisierte Testmatrix (mehrere Seeds, gleicher Bildausschnitt), danach offene Schwaechen gezielt beheben
4. Windows: Phase 1 abschliessen und ccusage-Auswertung erstellen
